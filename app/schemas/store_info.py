from pydantic import BaseModel, ConfigDict, EmailStr, Field


class StoreInfoBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150, description="Название магазина")
    address: str = Field(..., min_length=5, max_length=300, description="Адрес магазина")
    phone: str = Field(..., min_length=5, max_length=50, description="Контактный телефон")
    email: EmailStr = Field(..., description="Контактный email")
    telegram_url: str | None = Field(None, max_length=255, description="Ссылка на Telegram")
    working_hours: str = Field(..., min_length=2, max_length=150, description="График работы")
    about: str | None = Field(None, max_length=2000, description="Информация о магазине")


class StoreInfoUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=150)
    address: str | None = Field(None, min_length=5, max_length=300)
    phone: str | None = Field(None, min_length=5, max_length=50)
    email: EmailStr | None = None
    telegram_url: str | None = Field(None, max_length=255)
    working_hours: str | None = Field(None, min_length=2, max_length=150)
    about: str | None = Field(None, max_length=2000)


class StoreInfoResponse(StoreInfoBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
