from fastapi import FastAPI

from app.api.routers.auth import router as auth_router
from app.api.routers.catalog import router as catalog_router
from app.api.routers.store_info import router as store_info_router
app = FastAPI(title="Shop API")

app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(store_info_router)
@app.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
