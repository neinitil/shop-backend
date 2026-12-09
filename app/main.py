import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.api.routers.auth import router as auth_router
from app.api.routers.bookings import router as bookings_router
from app.api.routers.catalog import router as catalog_router
from app.api.routers.store_info import router as store_info_router
from app.core.config import settings
from app.core.redis import redis_pool
from app.services.worker import expired_bookings_worker

logging.basicConfig(
    level=logging.INFO if not settings.DEBUG else logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    worker_task = asyncio.create_task(expired_bookings_worker())
    yield
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass
    await redis_pool.aclose()


app = FastAPI(
    title="Online Store API",
    version="1.0.0",
    lifespan=lifespan,
    # В продакшене (DEBUG=False) скрываем Swagger и Redoc от посторонних глаз
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
)

# Настройка CORS для работы с фронтендом
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Перехват ошибок целостности БД (например, удаление категории с привязанными товарами)
@app.exception_handler(IntegrityError)
async def sqlalchemy_integrity_error_handler(request: Request, exc: IntegrityError):
    logger.warning(f"IntegrityError на {request.url.path}: {exc.orig}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Операция невозможна из-за связанных данных или нарушения ограничений БД."},
    )


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(store_info_router)
app.include_router(bookings_router)