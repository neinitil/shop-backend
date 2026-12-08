from decimal import Decimal
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.category import Category
from app.models.product import Product  # поправь импорт, если файлы моделей называются иначе
from app.schemas.catalog import (
    CategoryCreate,
    CategoryUpdate,
    ProductCreate,
    ProductUpdate,
)


class CatalogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    # ========================
    # Методы для Категорий
    # ========================

    async def get_categories(self) -> list[Category]:
        stmt = select(Category).order_by(Category.name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_category_by_id(self, category_id: int) -> Category | None:
        stmt = select(Category).where(Category.id == category_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_category_by_slug(self, slug: str) -> Category | None:
        stmt = select(Category).where(Category.slug == slug)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_category(self, data: CategoryCreate) -> Category:
        category = Category(**data.model_dump())
        self.session.add(category)
        await self.session.commit()
        await self.session.refresh(category)
        return category

    async def update_category(self, category: Category, data: CategoryUpdate) -> Category:
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(category, key, value)
        await self.session.commit()
        await self.session.refresh(category)
        return category

    async def delete_category(self, category: Category) -> None:
        await self.session.delete(category)
        await self.session.commit()

    # ========================
    # Методы для Товаров
    # ========================

    async def get_products(
        self,
        *,
        category_id: int | None = None,
        search: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        only_active: bool = True,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Product], int]:
        # Базовый список условий фильтрации
        conditions = []

        if only_active:
            conditions.append(Product.is_active.is_(True))
        if category_id is not None:
            conditions.append(Product.category_id == category_id)
        if min_price is not None:
            conditions.append(Product.price >= min_price)
        if max_price is not None:
            conditions.append(Product.price <= max_price)
        if search:
            search_pattern = f"%{search.strip()}%"
            conditions.append(
                or_(
                    Product.name.ilike(search_pattern),
                    Product.description.ilike(search_pattern),
                )
            )

        # 1. Считаем общее количество товаров под эти фильтры (для пагинации)
        count_stmt = select(func.count(Product.id)).where(*conditions)
        total_result = await self.session.execute(count_stmt)
        total = total_result.scalar_one()

        # 2. Получаем сами товары с подгрузкой категории (защита от N+1)
        stmt = (
            select(Product)
            .options(selectinload(Product.category))
            .where(*conditions)
            .order_by(Product.created_at.desc(), Product.id.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        items = list(result.scalars().all())

        return items, total

    async def get_product_by_id(
        self, product_id: int, only_active: bool = False
    ) -> Product | None:
        stmt = (
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.id == product_id)
        )
        if only_active:
            stmt = stmt.where(Product.is_active.is_(True))

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_product(self, data: ProductCreate) -> Product:
        product = Product(**data.model_dump())
        self.session.add(product)
        await self.session.commit()
        # Перезапрашиваем через get_product_by_id, чтобы гарантированно подгрузить relationship category
        return await self.get_product_by_id(product.id)  # type: ignore

    async def update_product(self, product: Product, data: ProductUpdate) -> Product:
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(product, key, value)
        await self.session.commit()
        # Перезапрашиваем, чтобы обновить связь category, если изменился category_id
        return await self.get_product_by_id(product.id)  # type: ignore

    async def delete_product(self, product: Product) -> None:
        await self.session.delete(product)
        await self.session.commit()