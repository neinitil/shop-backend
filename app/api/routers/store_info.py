from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_admin
from app.core.database import get_db
from app.core.redis import get_redis
from app.models.store_info import StoreInfo
from app.models.user import User
from app.schemas.store_info import StoreInfoBase, StoreInfoResponse

router = APIRouter(prefix="/store-info", tags=["Store Info"])

CACHE_KEY = "store:info"
CACHE_TTL = 3600  # 1 час


@router.get("", response_model=StoreInfoResponse)
async def get_store_info(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    cached = await redis.get(CACHE_KEY)
    if cached:
        return StoreInfoResponse.model_validate_json(cached)

    stmt = select(StoreInfo).limit(1)
    result = await db.execute(stmt)
    info = result.scalar_one_or_none()

    if not info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Информация о магазине еще не заполнена",
        )

    response_data = StoreInfoResponse.model_validate(info)
    await redis.set(CACHE_KEY, response_data.model_dump_json(), ex=CACHE_TTL)
    return response_data


@router.put("", response_model=StoreInfoResponse)
async def upsert_store_info(
    data: StoreInfoBase,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    _: User = Depends(get_current_admin),
):
    stmt = select(StoreInfo).limit(1)
    result = await db.execute(stmt)
    info = result.scalar_one_or_none()

    if info:
        for key, value in data.model_dump().items():
            setattr(info, key, value)
    else:
        info = StoreInfo(**data.model_dump())
        db.add(info)

    await db.commit()
    await db.refresh(info)

    # Инвалидируем кеш
    await redis.delete(CACHE_KEY)
    return info