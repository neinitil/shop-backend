from fastapi import FastAPI
import uvicorn

from app.api.routers.auth import router as auth_router

app = FastAPI(title="Shop API")

app.include_router(auth_router)


@app.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}