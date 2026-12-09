from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")

class RegisterPendingResponse(BaseModel):
    message: str
    email: EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=64, description="Пароль от 8 символов")
    telegram_id: int | None = None


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    telegram_id: int | None
    is_admin: bool
    is_active: bool
    created_at: datetime


    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
