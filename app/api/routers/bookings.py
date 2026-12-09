from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_admin, get_current_user
from app.core.database import get_db
from app.core.redis import get_redis
from app.models.booking import BookingStatus
from app.models.user import User
from app.repositories.booking_repo import BookingRepository
from app.schemas.booking import BookingConfirm, BookingCreate, BookingResponse
from app.services.booking_service import BookingService

router = APIRouter(prefix="/bookings", tags=["Bookings"])


# ========================
# Клиентские эндпоинты
# ========================

@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def create_booking(
    data: BookingCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(get_current_user),
):
    service = BookingService(db, redis)
    return await service.create_booking(current_user, data, background_tasks)


@router.post("/{booking_id}/confirm", response_model=BookingResponse)
async def confirm_booking(
    booking_id: int,
    data: BookingConfirm,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(get_current_user),
):
    service = BookingService(db, redis)
    return await service.confirm_booking(current_user, booking_id, data.code)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_my_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(get_current_user),
):
    service = BookingService(db, redis)
    return await service.cancel_booking(booking_id, current_user, is_admin=False)


@router.get("/my", response_model=list[BookingResponse])
async def list_my_bookings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    repo = BookingRepository(db)
    return await repo.get_user_bookings(current_user.id)


# ========================
# Админские эндпоинты
# ========================

@router.get("/admin/all", response_model=list[BookingResponse])
async def admin_list_bookings(
    status_filter: BookingStatus | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_admin),
):
    repo = BookingRepository(db)
    return await repo.get_all_bookings(status=status_filter, limit=limit, offset=offset)


@router.post("/admin/{booking_id}/complete", response_model=BookingResponse)
async def admin_complete_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    _: User = Depends(get_current_admin),
):
    service = BookingService(db, redis)
    return await service.complete_booking(booking_id)


@router.post("/admin/{booking_id}/cancel", response_model=BookingResponse)
async def admin_cancel_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    admin_user: User = Depends(get_current_admin),
):
    service = BookingService(db, redis)
    return await service.cancel_booking(booking_id, admin_user, is_admin=True)