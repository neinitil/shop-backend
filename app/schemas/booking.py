from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from app.models.booking import BookingStatus


class BookingCreate(BaseModel):
    product_id: int = Field(..., gt=0, description="ID товара")
    quantity: int = Field(..., gt=0, le=100, description="Количество единиц товара")


class BookingConfirm(BaseModel):
    code: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$", description="6-значный код из email")


class BookingProductShort(BaseModel):
    id: int
    name: str
    price: Decimal
    image_url: str | None = None

    model_config = ConfigDict(from_attributes=True)


class BookingResponse(BaseModel):
    id: int
    user_id: int
    product_id: int
    quantity: int
    status: BookingStatus
    expires_at: datetime
    created_at: datetime
    product: BookingProductShort

    model_config = ConfigDict(from_attributes=True)
