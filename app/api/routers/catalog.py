from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_admin
from app.core.database import get_db
from app.core.redis import get_redis
from app.models.user import User
from app.repositories.catalog_repo import CatalogRepository
from app.schemas.catalog import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
)

router = APIRouter(prefix="/catalog", tags=["Catalog"])

CACHE_TTL = 300  # 5 минут


# ========================
# Утилита инвалидации кеша
# ========================

async def invalidate_catalog_cache(redis: Redis, product_id: int | None = None) -> None:
    keys_to_delete = ["catalog:categories"]
    if product_id is not None:
        keys_to_delete.append(f"catalog:product:{product_id}")

    # Безопасно собираем все кешированные списки товаров с разными фильтрами
    async for key in redis.scan_iter(match="catalog:products:*"):
        keys_to_delete.append(key)

    if keys_to_delete:
        await redis.delete(*keys_to_delete)


# ========================
# Публичные эндпоинты (с кешем)
# ========================

@router.get("/categories", response_model=list[CategoryResponse])
async def list_categories(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    cache_key = "catalog:categories"
    cached = await redis.get(cache_key)
    if cached:
        # Валидируем JSON-список обратно в Pydantic-модели
        from pydantic import TypeAdapter
        return TypeAdapter(list[CategoryResponse]).validate_json(cached)

    repo = CatalogRepository(db)
    categories = await repo.get_categories()
    response_data = [CategoryResponse.model_validate(c) for c in categories]

    from pydantic import TypeAdapter
    await redis.set(
        cache_key,
        TypeAdapter(list[CategoryResponse]).dump_json(response_data),
        ex=CACHE_TTL,
    )
    return response_data


@router.get("/products", response_model=ProductListResponse)
async def list_products(
    category_id: int | None = Query(None, gt=0, description="Фильтр по ID категории"),
    search: str | None = Query(None, min_length=1, max_length=100, description="Поиск по названию/описанию"),
    min_price: Decimal | None = Query(None, ge=0, description="Минимальная цена"),
    max_price: Decimal | None = Query(None, ge=0, description="Максимальная цена"),
    limit: int = Query(20, ge=1, le=100, description="Количество элементов"),
    offset: int = Query(0, ge=0, description="Смещение"),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    normalized_search = search.strip().lower() if search else ""
    cache_key = (
        f"catalog:products:cat={category_id}:q={normalized_search}:"
        f"min={min_price}:max={max_price}:lim={limit}:off={offset}"
    )

    cached = await redis.get(cache_key)
    if cached:
        return ProductListResponse.model_validate_json(cached)

    repo = CatalogRepository(db)
    items, total = await repo.get_products(
        category_id=category_id,
        search=search,
        min_price=min_price,
        max_price=max_price,
        only_active=True,  # Публичный каталог показывает только активные товары
        limit=limit,
        offset=offset,
    )

    response_data = ProductListResponse(
        items=[ProductResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )

    await redis.set(cache_key, response_data.model_dump_json(), ex=CACHE_TTL)
    return response_data


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    cache_key = f"catalog:product:{product_id}"
    cached = await redis.get(cache_key)
    if cached:
        return ProductResponse.model_validate_json(cached)

    repo = CatalogRepository(db)
    product = await repo.get_product_by_id(product_id, only_active=True)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Товар не найден")

    response_data = ProductResponse.model_validate(product)
    await redis.set(cache_key, response_data.model_dump_json(), ex=CACHE_TTL)
    return response_data


# ========================
# Админские эндпоинты (CRUD + сброс кеша)
# ========================

@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    _: User = Depends(get_current_admin),
):
    repo = CatalogRepository(db)
    existing = await repo.get_category_by_slug(data.slug)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Категория с таким slug уже существует",
        )

    category = await repo.create_category(data)
    await invalidate_catalog_cache(redis)
    return category


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    data: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    _: User = Depends(get_current_admin),
):
    repo = CatalogRepository(db)
    category = await repo.get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категория не найдена")

    if data.slug and data.slug != category.slug:
        existing = await repo.get_category_by_slug(data.slug)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Категория с таким slug уже существует",
            )

    updated = await repo.update_category(category, data)
    await invalidate_catalog_cache(redis)
    return updated


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    _: User = Depends(get_current_admin),
):
    repo = CatalogRepository(db)
    category = await repo.get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Категория не найдена")

    await repo.delete_category(category)
    await invalidate_catalog_cache(redis)


@router.post("/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    _: User = Depends(get_current_admin),
):
    repo = CatalogRepository(db)
    category = await repo.get_category_by_id(data.category_id)
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Указанная категория не найдена")

    product = await repo.create_product(data)
    await invalidate_catalog_cache(redis)
    return product


@router.patch("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    _: User = Depends(get_current_admin),
):
    repo = CatalogRepository(db)
    product = await repo.get_product_by_id(product_id, only_active=False)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Товар не найден")

    if data.category_id is not None:
        category = await repo.get_category_by_id(data.category_id)
        if not category:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Новая категория не найдена")

    updated = await repo.update_product(product, data)
    await invalidate_catalog_cache(redis, product_id=product_id)
    return updated


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    _: User = Depends(get_current_admin),
):
    repo = CatalogRepository(db)
    product = await repo.get_product_by_id(product_id, only_active=False)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Товар не найдена")

    await repo.delete_product(product)
    await invalidate_catalog_cache(redis, product_id=product_id)