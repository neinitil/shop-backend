from collections.abc import AsyncGenerator

import redis.asyncio as redis

from app.core.config import settings

# Создаём пул соединений с Redis, чтобы не открывать новое подключение на каждый запрос
redis_pool = redis.ConnectionPool.from_url(
    settings.REDIS_URL,
    decode_responses=True,  # Автоматически декодирует байты b"..." в обычные строки str
)


async def get_redis() -> AsyncGenerator[redis.Redis, None]:
    client = redis.Redis(connection_pool=redis_pool)
    try:
        yield client
    finally:
        await client.aclose()