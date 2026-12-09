from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.booking import Booking, BookingStatus
from app.models.product import Product


class BookingRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_product_for_update(self, product_id: int) -> Product | None:
        """Блокирует строку товара до конца текущей транзакции (SELECT ... FOR UPDATE)."""
        stmt = select(Product).where(Product.id == product_id).with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_booking_for_update(self, booking_id: int) -> Booking | None:
        """Блокирует строку брони до конца текущей транзакции."""
        stmt = (
            select(Booking)
            .options(selectinload(Booking.product))
            .where(Booking.id == booking_id)
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_booking_by_id(self, booking_id: int) -> Booking | None:
        stmt = (
            select(Booking)
            .options(selectinload(Booking.product))
            .where(Booking.id == booking_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_bookings(self, user_id: int) -> list[Booking]:
        stmt = (
            select(Booking)
            .options(selectinload(Booking.product))
            .where(Booking.user_id == user_id)
            .order_by(Booking.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_products_for_update(self, product_ids: list[int]) -> dict[int, Product]:
        """Блокирует список товаров в строгом порядке по ID (защита от deadlock)."""
        if not product_ids:
            return {}
        stmt = (
            select(Product)
            .where(Product.id.in_(sorted(set(product_ids))))
            .order_by(Product.id.asc())
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        products = result.scalars().all()
        return {p.id: p for p in products}

    async def get_all_bookings(
        self,
        status: BookingStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Booking]:
        stmt = select(Booking).options(selectinload(Booking.product))
        if status is not None:
            stmt = stmt.where(Booking.status == status)
        stmt = stmt.order_by(Booking.created_at.desc()).limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_expired_active_bookings(self, limit: int = 100) -> list[Booking]:
        """Находит просроченные брони в статусах pending_confirmation или confirmed."""
        now = datetime.now(timezone.utc)
        stmt = (
            select(Booking)
            .where(
                Booking.status.in_(
                    [BookingStatus.PENDING_CONFIRMATION, BookingStatus.CONFIRMED]
                ),
                Booking.expires_at <= now,
            )
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
