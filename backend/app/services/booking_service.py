import secrets
from datetime import datetime, timedelta, timezone
import logging
from fastapi import BackgroundTasks, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routers.catalog import invalidate_catalog_cache
from app.models.booking import Booking, BookingStatus
from app.models.user import User
from app.repositories.booking_repo import BookingRepository
from app.schemas.booking import BookingCreate
from app.services.email_service import EmailService

CONFIRMATION_TTL_MINUTES = 15
RESERVATION_TTL_HOURS = 24

logger = logging.getLogger(__name__)
def _generate_confirmation_code() -> str:
    """Генерирует криптографически стойкий 6-значный цифровой код."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _now_matching(dt: datetime | None = None) -> datetime:
    """Возвращает текущее UTC-время, совместимое по tzinfo с переданным datetime из БД."""
    now = datetime.now(timezone.utc)
    if dt is not None and dt.tzinfo is None:
        return now.replace(tzinfo=None)
    return now


class BookingService:
    def __init__(self, session: AsyncSession, redis: Redis):
        self.session = session
        self.redis = redis
        self.repo = BookingRepository(session)

    async def create_booking(
        self,
        user: User,
        data: BookingCreate,
        background_tasks: BackgroundTasks,
    ) -> Booking:

        product = await self.repo.get_product_for_update(data.product_id)
        if not product or not product.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Товар не найден или недоступен для бронирования",
            )

        if product.stock_quantity < data.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Недостаточно товара на складе. Доступно: {product.stock_quantity} шт.",
            )


        product.stock_quantity -= data.quantity


        code = _generate_confirmation_code()
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(minutes=CONFIRMATION_TTL_MINUTES)

        booking = Booking(
            user_id=user.id,
            product_id=product.id,
            quantity=data.quantity,
            status=BookingStatus.PENDING_CONFIRMATION,
            confirmation_code=code,
            expires_at=expires_at,
        )
        self.session.add(booking)
        await self.session.commit()


        await invalidate_catalog_cache(self.redis, product_id=product.id)


        background_tasks.add_task(
            EmailService.send_booking_confirmation_code,
            to_email=user.email,
            code=code,
            product_name=product.name,
            quantity=data.quantity,
        )


        created = await self.repo.get_booking_by_id(booking.id)
        return created

    async def confirm_booking(
        self,
        user: User,
        booking_id: int,
        code: str,
    ) -> Booking:
        # 1. Легкое чтение без блокировки, чтобы узнать product_id
        booking_preview = await self.repo.get_booking_by_id(booking_id)
        if not booking_preview or booking_preview.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Бронь не найдена",
            )

        # 2. Канонический порядок блокировок: СНАЧАЛА Product, ПОТОМ Booking
        product = await self.repo.get_product_for_update(booking_preview.product_id)
        booking = await self.repo.get_booking_for_update(booking_id)

        if not booking or booking.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Бронь не найдена",
            )

        if booking.status != BookingStatus.PENDING_CONFIRMATION:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Невозможно подтвердить бронь в статусе '{booking.status.value}'",
            )

        now = _now_matching(booking.expires_at)
        if booking.expires_at <= now:
            if product:
                product.stock_quantity += booking.quantity
            booking.status = BookingStatus.EXPIRED
            booking.confirmation_code = None
            await self.session.commit()
            await invalidate_catalog_cache(self.redis, product_id=booking.product_id)

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Время подтверждения истекло (15 минут). Бронь аннулирована, оформите новую.",
            )

        if not booking.confirmation_code or not secrets.compare_digest(booking.confirmation_code, code):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Неверный код подтверждения",
            )

        booking.status = BookingStatus.CONFIRMED
        booking.confirmation_code = None
        booking.expires_at = now + timedelta(hours=RESERVATION_TTL_HOURS)

        await self.session.commit()
        return await self.repo.get_booking_by_id(booking.id)

    async def cancel_booking(
        self,
        booking_id: int,
        user: User,
        is_admin: bool = False,
    ) -> Booking:
        # 1. Легкое чтение без блокировки
        booking_preview = await self.repo.get_booking_by_id(booking_id)
        if not booking_preview or (not is_admin and booking_preview.user_id != user.id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Бронь не найдена",
            )

        # 2. Канонический порядок блокировок: СНАЧАЛА Product, ПОТОМ Booking
        product = await self.repo.get_product_for_update(booking_preview.product_id)
        booking = await self.repo.get_booking_for_update(booking_id)

        if not booking or (not is_admin and booking.user_id != user.id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Бронь не найдена",
            )

        if booking.status not in (
            BookingStatus.PENDING_CONFIRMATION,
            BookingStatus.CONFIRMED,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Нельзя отменить бронь в статусе '{booking.status.value}'",
            )

        if product:
            product.stock_quantity += booking.quantity

        booking.status = BookingStatus.CANCELLED
        booking.confirmation_code = None
        await self.session.commit()

        await invalidate_catalog_cache(self.redis, product_id=booking.product_id)
        return await self.repo.get_booking_by_id(booking.id)

    async def complete_booking(self, booking_id: int) -> Booking:
        booking = await self.repo.get_booking_for_update(booking_id)
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Бронь не найдена",
            )

        if booking.status != BookingStatus.CONFIRMED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Выдать можно только подтвержденную бронь (текущий статус: '{booking.status.value}')",
            )

        booking.status = BookingStatus.COMPLETED
        await self.session.commit()
        return await self.repo.get_booking_by_id(booking.id)
    async def release_expired_bookings(self) -> int:
        expired_bookings = await self.repo.get_expired_active_bookings(limit=100)
        if not expired_bookings:
            return 0

        # Собираем все уникальные ID товаров и блокируем их ОДНИМ запросом по возрастанию ID
        product_ids = [b.product_id for b in expired_bookings]
        products_map = await self.repo.get_products_for_update(product_ids)

        for booking in expired_bookings:
            product = products_map.get(booking.product_id)
            if product:
                product.stock_quantity += booking.quantity

            booking.status = BookingStatus.EXPIRED
            booking.confirmation_code = None

        await self.session.commit()

        for product_id in products_map.keys():
            await invalidate_catalog_cache(self.redis, product_id=product_id)

        logger.info(f"Фоновый воркер: освобождено просроченных броней — {len(expired_bookings)} шт.")
        return len(expired_bookings)
