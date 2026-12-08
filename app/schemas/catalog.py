from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


# ========================
# Схемы для Категорий
# ========================

class CategoryBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, description="Название категории")
    slug: str = Field(
        ...,
        min_length=2,
        max_length=100,
        pattern=r"^[a-z0-9-]+$",
        description="URL-идентификатор (только строчные латинские буквы, цифры и дефис)",
    )


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=100)
    slug: str | None = Field(None, min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")


class CategoryResponse(CategoryBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


# ========================
# Схемы для Товаров
# ========================

class ProductBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=200, description="Название товара")
    description: str | None = Field(None, max_length=2000, description="Описание товара")
    price: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2, description="Цена товара")
    image_url: str | None = Field(None, max_length=500, description="Ссылка на изображение")
    stock_quantity: int = Field(default=0, ge=0, description="Доступный остаток на складе")
    is_active: bool = Field(default=True, description="Отображать ли товар в каталоге")
    category_id: int = Field(..., gt=0, description="ID категории")


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=200)
    description: str | None = Field(None, max_length=2000)
    price: Decimal | None = Field(None, gt=0, max_digits=10, decimal_places=2)
    image_url: str | None = Field(None, max_length=500)
    stock_quantity: int | None = Field(None, ge=0)
    is_active: bool | None = None
    category_id: int | None = Field(None, gt=0)


class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    # Вложенная схема категории — пригодится для отображения карточки товара без лишних запросов
    category: CategoryResponse

    model_config = ConfigDict(from_attributes=True)

class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    limit: int
    offset: int