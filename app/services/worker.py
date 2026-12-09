import asyncio
import logging

import redis.asyncio as redis

from app.core.database import async_session_maker
from app.core.redis import redis_pool
from app.services.booking_service import BookingService

logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = 60  # Проверка раз в минуту


async def expired_bookings_worker() -> None:
    logger.info("Фоновый воркер очистки просроченных броней запущен.")
    while True:
        try:
            async with async_session_maker() as session:
                async with redis.Redis(connection_pool=redis_pool) as redis_client:
                    service = BookingService(session, redis_client)
                    await service.release_expired_bookings()
        except asyncio.CancelledError:
            logger.info("Фоновый воркер очистки просроченных броней остановлен.")
            break
        except Exception as e:
            logger.error(f"Ошибка в фоновом воркере очистки броней: {e}")

        await asyncio.sleep(CHECK_INTERVAL_SECONDS)