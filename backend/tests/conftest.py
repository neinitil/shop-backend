import pytest
import pytest_asyncio
import redis.asyncio as redis
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.core.database import async_session_maker, engine
from app.core.redis import redis_pool
from app.main import app
from app.services.email_service import EmailService


@pytest.fixture
def sent_emails(monkeypatch):
    """Перехватывает отправку писем и сохраняет их в список в памяти."""
    emails: list[dict] = []

    async def fake_send_code(
        to_email: str, code: str, product_name: str, quantity: int
    ) -> None:
        emails.append(
            {
                "to_email": to_email,
                "code": code,
                "product_name": product_name,
                "quantity": quantity,
            }
        )
    @staticmethod
    async def fake_send_reg_code(*args, **kwargs) -> None:
        to_email = args[-2] if len(args) >= 2 else kwargs.get("to_email")
        code = args[-1] if len(args) >= 1 else kwargs.get("code")
        emails.append({"to_email": to_email, "code": code})

    monkeypatch.setattr(
        EmailService, "send_booking_confirmation_code", fake_send_code
    )
    monkeypatch.setattr(
        EmailService, "send_registration_code", fake_send_reg_code
    )
    return emails


@pytest_asyncio.fixture(autouse=True, loop_scope="session")
async def clean_state():
    """Очищает таблицы PostgreSQL и кеш Redis перед каждым тестом."""
    async with async_session_maker() as session:
        await session.execute(
            text(
                "TRUNCATE TABLE bookings, products, categories, users RESTART IDENTITY CASCADE"
            )
        )
        await session.commit()

    async with redis.Redis(connection_pool=redis_pool) as redis_client:
        await redis_client.flushdb()

    yield
    await engine.dispose()
    await redis_pool.aclose()


@pytest_asyncio.fixture(loop_scope="session")
async def client():
    """Асинхронный HTTP-клиент для тестирования FastAPI-приложения."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
