import pytest
from httpx import AsyncClient
from sqlalchemy import update

from app.core.database import async_session_maker
from app.models.user import User


@pytest.mark.asyncio(loop_scope="session")
async def test_full_booking_and_security_flow(
    client: AsyncClient, sent_emails: list[dict]
):
    # 1. Регистрируем админа и обычного покупателя
    admin_creds = {"email": "admin@test.com", "password": "StrongPassword123!"}
    buyer_creds = {"email": "buyer@test.com", "password": "StrongPassword123!"}

    res = await client.post("/auth/register", json=admin_creds)
    assert res.status_code == 201

    res = await client.post("/auth/register", json=buyer_creds)
    assert res.status_code == 201

    # Выдаем права администратора первому пользователю
    async with async_session_maker() as session:
        await session.execute(
            update(User)
            .where(User.email == admin_creds["email"])
            .values(is_admin=True)
        )
        await session.commit()

    # 2. Логинимся обоими пользователями и получаем JWT-токены
    admin_login = await client.post(
        "/auth/login",
        data={"username": admin_creds["email"], "password": admin_creds["password"]},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    buyer_login = await client.post(
        "/auth/login",
        data={"username": buyer_creds["email"], "password": buyer_creds["password"]},
    )
    assert buyer_login.status_code == 200
    buyer_headers = {"Authorization": f"Bearer {buyer_login.json()['access_token']}"}

    # 3. Проверяем защиту админки: обычный покупатель не может создать категорию
    forbidden_res = await client.post(
        "/catalog/categories",
        json={"name": "Смартфоны", "slug": "smartphones"},
        headers=buyer_headers,
    )
    assert forbidden_res.status_code == 403

    # 4. Админ создает категорию и товар (остаток: 5 шт.)
    cat_res = await client.post(
        "/catalog/categories",
        json={"name": "Смартфоны", "slug": "smartphones"},
        headers=admin_headers,
    )
    assert cat_res.status_code == 201
    category_id = cat_res.json()["id"]

    prod_res = await client.post(
        "/catalog/products",
        json={
            "name": "iPhone 16 Pro",
            "description": "Флагман",
            "price": "120000.00",
            "stock_quantity": 5,
            "is_active": True,
            "category_id": category_id,
        },
        headers=admin_headers,
    )
    assert prod_res.status_code == 201
    product_id = prod_res.json()["id"]

    # 5. Покупатель бронирует 2 единицы товара
    booking_res = await client.post(
        "/bookings",
        json={"product_id": product_id, "quantity": 2},
        headers=buyer_headers,
    )
    assert booking_res.status_code == 201
    booking_data = booking_res.json()
    booking_id = booking_data["id"]
    assert booking_data["status"] == "pending_confirmation"

    # Проверяем, что остаток в каталоге уменьшился с 5 до 3
    catalog_res = await client.get(f"/catalog/products/{product_id}")
    assert catalog_res.json()["stock_quantity"] == 3

    # Проверяем, что перехватчик поймал письмо с 6-значным кодом
    assert len(sent_emails) == 1
    secret_code = sent_emails[0]["code"]
    assert len(secret_code) == 6

    # 6. Пробуем ввести неверный код -> ожидаем 400
    bad_confirm = await client.post(
        f"/bookings/{booking_id}/confirm",
        json={"code": "000000" if secret_code != "000000" else "111111"},
        headers=buyer_headers,
    )
    assert bad_confirm.status_code == 400

    # 7. Вводим правильный код -> бронь подтверждена!
    good_confirm = await client.post(
        f"/bookings/{booking_id}/confirm",
        json={"code": secret_code},
        headers=buyer_headers,
    )
    assert good_confirm.status_code == 200
    assert good_confirm.json()["status"] == "confirmed"


@pytest.mark.asyncio(loop_scope="session")
async def test_cannot_book_more_than_stock(
    client: AsyncClient, sent_emails: list[dict]
):
    await client.post(
        "/auth/register",
        json={"email": "u1@test.com", "password": "StrongPassword123!"},
    )
    async with async_session_maker() as session:
        await session.execute(
            update(User).where(User.email == "u1@test.com").values(is_admin=True)
        )
        await session.commit()

    login = await client.post(
        "/auth/login",
        data={"username": "u1@test.com", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    cat = await client.post(
        "/catalog/categories",
        json={"name": "Ноутбуки", "slug": "laptops"},
        headers=headers,
    )
    prod = await client.post(
        "/catalog/products",
        json={
            "name": "MacBook Air",
            "price": "100000.00",
            "stock_quantity": 1,
            "category_id": cat.json()["id"],
        },
        headers=headers,
    )
    product_id = prod.json()["id"]

    # Пробуем забронировать 2 шт. при остатке 1 шт. -> ожидаем 400
    res = await client.post(
        "/bookings",
        json={"product_id": product_id, "quantity": 2},
        headers=headers,
    )
    assert res.status_code == 400
    assert len(sent_emails) == 0


@pytest.mark.asyncio(loop_scope="session")
async def test_cancel_booking_restores_stock(
    client: AsyncClient, sent_emails: list[dict]
):
    await client.post(
        "/auth/register",
        json={"email": "u2@test.com", "password": "StrongPassword123!"},
    )
    async with async_session_maker() as session:
        await session.execute(
            update(User).where(User.email == "u2@test.com").values(is_admin=True)
        )
        await session.commit()

    login = await client.post(
        "/auth/login",
        data={"username": "u2@test.com", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    cat = await client.post(
        "/catalog/categories",
        json={"name": "Часы", "slug": "watches"},
        headers=headers,
    )
    prod = await client.post(
        "/catalog/products",
        json={
            "name": "Apple Watch",
            "price": "40000.00",
            "stock_quantity": 10,
            "category_id": cat.json()["id"],
        },
        headers=headers,
    )
    product_id = prod.json()["id"]

    # Бронируем 4 шт. -> остаток становится 6
    booking = await client.post(
        "/bookings",
        json={"product_id": product_id, "quantity": 4},
        headers=headers,
    )
    booking_id = booking.json()["id"]
    assert (await client.get(f"/catalog/products/{product_id}")).json()[
        "stock_quantity"
    ] == 6

    # Отменяем бронь -> остаток снова возвращается к 10
    cancel_res = await client.post(
        f"/bookings/{booking_id}/cancel", headers=headers
    )
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"
    assert (await client.get(f"/catalog/products/{product_id}")).json()[
        "stock_quantity"
    ] == 10