import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.routers.auth import router as auth_router
from app.api.routers.bookings import router as bookings_router
from app.api.routers.catalog import router as catalog_router
from app.api.routers.store_info import router as store_info_router
from app.services.worker import expired_bookings_worker


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Запускаем фоновую задачу при старте сервера
    worker_task = asyncio.create_task(expired_bookings_worker())
    yield
    # Аккуратно отменяем задачу при остановке сервера
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="Online Store API", lifespan=lifespan)

# Подключаем роутеры
app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(store_info_router)
app.include_router(bookings_router)
