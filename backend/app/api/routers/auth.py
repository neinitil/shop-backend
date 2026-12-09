import json
import secrets
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.redis import get_redis
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import (
    RegisterPendingResponse,
    Token,
    UserCreate,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.email_service import EmailService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=RegisterPendingResponse, status_code=status.HTTP_202_ACCEPTED)
async def register(
    user_in: UserCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    repo = UserRepository(db)
    existing_user = await repo.get_by_email(user_in.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже зарегистрирован",
        )

    code = f"{secrets.randbelow(900000) + 100000}"
    payload = {
        "hashed_password": hash_password(user_in.password),
        "code": code,
        "attempts": 0,
    }
    await redis.set(f"reg_verify:{user_in.email}", json.dumps(payload), ex=600)

    email_service = EmailService()
    background_tasks.add_task(email_service.send_registration_code, user_in.email, code)

    return RegisterPendingResponse(
        message="Код подтверждения отправлен на ваш email",
        email=user_in.email,
    )


@router.post("/verify-email", response_model=Token, status_code=status.HTTP_201_CREATED)
async def verify_email(
    data: VerifyEmailRequest,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    redis_key = f"reg_verify:{data.email}"
    raw_data = await redis.get(redis_key)
    if not raw_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Код подтверждения истек или регистрация не найдена. Запросите код заново.",
        )

    pending = json.loads(raw_data)

    if not secrets.compare_digest(pending["code"], data.code):
        pending["attempts"] = pending.get("attempts", 0) + 1
        if pending["attempts"] >= 5:
            await redis.delete(redis_key)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Превышено количество попыток. Пройдите регистрацию заново.",
            )
        ttl = await redis.ttl(redis_key)
        await redis.set(redis_key, json.dumps(pending), ex=max(ttl, 60))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный код подтверждения",
        )

    repo = UserRepository(db)
    if await repo.get_by_email(data.email):
        await redis.delete(redis_key)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует",
        )

    user = User(
        email=data.email,
        hashed_password=pending["hashed_password"],
        is_active=True,
        is_admin=False,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    await redis.delete(redis_key)

    access_token = create_access_token(subject=str(user.id))
    return Token(access_token=access_token, token_type="bearer")

@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    repo = UserRepository(db)
    user = await repo.get_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь деактивирован",
        )

    access_token = create_access_token(subject=str(user.id))
    return Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user