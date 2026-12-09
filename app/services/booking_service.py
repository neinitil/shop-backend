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
        # 1. Блокируем строку товара в БД до конца транзакции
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

        # 2. Замораживаем остаток (уменьшаем stock_quantity)
        product.stock_quantity -= data.quantity

        # 3. Создаем запись брони на 15 минут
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

        # 4. Сбрасываем кеш товара и списков каталога в Redis
        await invalidate_catalog_cache(self.redis, product_id=product.id)

        # 5. Ставим отправку письма в фоновую задачу FastAPI (чтобы не тормозить ответ)
        background_tasks.add_task(
            EmailService.send_booking_confirmation_code,
            to_email=user.email,
            code=code,
            product_name=product.name,
            quantity=data.quantity,
        )

        # Перезагружаем бронь с relationship product для ответа
        created = await self.repo.get_booking_by_id(booking.id)
        return created  # type: ignore

    async def confirm_booking(
        self,
        user: User,
        booking_id: int,
        code: str,
    ) -> Booking:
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
            # Бронь уже протухла — возвращаем товар на склад прямо сейчас
            product = await self.repo.get_product_for_update(booking.product_id)
            if product:
                product.stock_quantity += booking.quantity
            booking.status = BookingStatus.EXPIRED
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

        # Переводим в подтвержденную бронь на 24 часа
        booking.status = BookingStatus.CONFIRMED
        booking.confirmation_code = None  # Код одноразовый, очищаем
        booking.expires_at = now + timedelta(hours=RESERVATION_TTL_HOURS)

        await self.session.commit()
        return await self.repo.get_booking_by_id(booking.id)  # type: ignore

    async def cancel_booking(
        self,
        booking_id: int,
        user: User,
        is_admin: bool = False,
    ) -> Booking:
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

        # Возвращаем замороженный остаток на склад
        product = await self.repo.get_product_for_update(booking.product_id)
        if product:
            product.stock_quantity += booking.quantity

        booking.status = BookingStatus.CANCELLED
        booking.confirmation_code = None
        await self.session.commit()

        await invalidate_catalog_cache(self.redis, product_id=booking.product_id)
        return await self.repo.get_booking_by_id(booking.id)  # type: ignore

    async def complete_booking(self, booking_id: int) -> Booking:
        """Админский метод: клиент пришел в магазин, оплатил и забрал товар."""
        booking = await self.repo.get_booking_for_update(booking_id)
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Бронь не найдена",
            )

        if booking.status != BookingStatus.CONFIRMED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Завершить можно только подтвержденную бронь (confirmed)",
            )

        booking.status = BookingStatus.COMPLETED
        await self.session.commit()
        return await self.repo.get_booking_by_id(booking.id)  # type: ignore

    async def release_expired_bookings(self) -> int:
        """
        Находит просроченные брони, переводит их в статус expired
        и возвращает замороженный остаток обратно на склад.
        Возвращает количество обработанных броней.
        """
        expired_bookings = await self.repo.get_expired_active_bookings(limit=100)
        if not expired_bookings:
            return 0

        affected_product_ids: set[int] = set()

        for booking in expired_bookings:
            product = await self.repo.get_product_for_update(booking.product_id)
            if product:
                product.stock_quantity += booking.quantity
                affected_product_ids.add(product.id)

            booking.status = BookingStatus.EXPIRED
            booking.confirmation_code = None

        await self.session.commit()

        # Инвалидируем кеш только для тех товаров, чьи остатки изменились
        for product_id in affected_product_ids:
            await invalidate_catalog_cache(self.redis, product_id=product_id)

        logger.info(f"Фоновый воркер: освобождено просроченных броней — {len(expired_bookings)} шт.")
        return len(expired_bookings)