# Shop Backend API

Асинхронный REST API для интернет-магазина с каталогом товаров, кешированием в Redis, двухэтапным бронированием товаров (с подтверждением по email и заморозкой остатка на 24 часа) и панелью администратора.

## Стек технологий

* **Язык и фреймворк:** Python 3.12+, FastAPI, Pydantic v2 (`pydantic-settings`)
* **База данных и ORM:** PostgreSQL 16, SQLAlchemy 2.0 (async + `asyncpg`), Alembic (асинхронные миграции)
* **Кеширование:** Redis 7 (`redis.asyncio`)
* **Безопасность и почта:** JWT (`PyJWT`), хеширование паролей Argon2 (`pwdlib`), асинхронная отправка писем (`aiosmtplib`)
* **Инфраструктура и тесты:** Docker, Docker Compose, Pytest, `pytest-asyncio`, HTTPX

---

## Ключевые возможности

1. **Авторизация и управление доступом (RBAC):**
   * Регистрация и аутентификация по JWT (OAuth2 Password Bearer).
   * Разделение прав на обычных пользователей и администраторов (`is_admin`).
2. **Каталог и информация о магазине:**
   * Фильтрация товаров по категории, диапазону цен, поисковому запросу (`ilike`) и пагинация (`limit` / `offset`).
   * Защита от проблемы N+1 запросов через `selectinload`.
   * Кеширование категорий, списков товаров, карточек товаров и контактов магазина в Redis с автоматической инвалидацией при изменениях со стороны администратора.
3. **Двухэтапное бронирование с защитой от гонок (Race Conditions):**
   * **Этап 1:** При создании брони строка товара блокируется в транзакции через `SELECT ... FOR UPDATE`, остаток замораживается на 15 минут, а пользователю на email отправляется 6-значный код подтверждения.
   * **Этап 2:** После ввода кода бронь переходит в статус `confirmed` и закрепляется за клиентом на 24 часа.
   * **Фоновый воркер:** Асинхронная задача (`lifespan`) каждую минуту проверяет просроченные брони (`SELECT ... FOR UPDATE SKIP LOCKED`), переводит их в `expired`, возвращает остаток на склад и сбрасывает кеш товара в Redis.

---

## Архитектура проекта

Проект построен по слоистой архитектуре с четким разделением ответственности:

```text
├── alembic/                 # Миграции базы данных
├── app/
│   ├── api/
│   │   ├── dependencies.py  # Зависимости (текущий пользователь, проверка прав админа)
│   │   └── routers/         # HTTP-роутеры (auth, catalog, bookings, store_info)
│   ├── core/                # Конфигурация, подключение к PostgreSQL и пулу Redis
│   ├── models/              # ORM-модели SQLAlchemy 2.0
│   ├── repositories/        # Слой работы с БД и SQL-запросами
│   ├── schemas/             # Pydantic-схемы валидации и сериализации
│   ├── services/            # Бизнес-логика, SMTP-сервис, фоновый воркер
│   └── main.py              # Точка входа FastAPI, CORS, lifespan, обработчики ошибок
├── tests/                   # Интеграционные тесты (pytest + httpx)
├── docker-compose.yml       # Оркестрация backend, PostgreSQL и Redis
├── dockerfile               # Сборка образа приложения
└── requirements.txt         # Зависимости проекта
```

---

## Быстрый запуск (Docker Compose)

### 1. Клонирование репозитория
```bash
git clone https://github.com
cd shop-backend
```

### 2. Настройка переменных окружения
Создайте файл `.env` на основе шаблона `.env.example` и заполните свои значения:
```bash
cp .env.example .env
```

Пример основных переменных в `.env`:
```env
DEBUG=True
SECRET_KEY=your-super-secret-jwt-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=shop_db
POSTGRES_HOST=localhost
POSTGRES_PORT=5433

REDIS_HOST=localhost
REDIS_PORT=6379

SMTP_HOST=smtp.mail.ru
SMTP_PORT=465
SMTP_USER=your_email@mail.ru
SMTP_PASSWORD=your_app_password
SMTP_FROM_EMAIL=your_email@mail.ru
SMTP_USE_TLS=True
```

### 3. Запуск контейнеров и применение миграций
```bash
docker compose up -d --build
docker compose exec backend alembic upgrade head
```

После запуска API будет доступно по адресу `http://127.0.0.1:8000`, а интерактивная документация Swagger UI (при `DEBUG=True`) — по адресу `http://127.0.0`.

### 4. Выдача прав администратора
Чтобы назначить пользователя администратором, выполните SQL-запрос в контейнере БД:
```bash
docker compose exec db psql -U postgres -d shop_db -c "UPDATE users SET is_admin = true WHERE email = 'your_email@mail.ru';"
```

---

## Основные эндпоинты API

| Метод | Путь | Доступ | Описание |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Публичный | Проверка работоспособности сервиса |
| `POST` | `/auth/register` | Публичный | Регистрация нового пользователя |
| `POST` | `/auth/login` | Публичный | Получение JWT-токена |
| `GET` | `/auth/me` | Пользователь | Информация о текущем профиле |
| `GET` | `/catalog/categories` | Публичный | Список категорий (кешируется в Redis) |
| `GET` | `/catalog/products` | Публичный | Список товаров с фильтрами и пагинацией |
| `GET` | `/catalog/products/{id}` | Публичный | Карточка товара |
| `POST/PATCH/DELETE` | `/catalog/...` | Админ | Управление категориями и товарами (со сбросом кеша) |
| `GET` / `PUT` | `/store-info` | Публичный / Админ | Просмотр и обновление контактов магазина |
| `POST` | `/bookings` | Пользователь | Создание брони и отправка кода на email |
| `POST` | `/bookings/{id}/confirm` | Пользователь | Подтверждение брони 6-значным кодом |
| `POST` | `/bookings/{id}/cancel` | Пользователь | Отмена брони с возвратом остатка |
| `GET` | `/bookings/my` | Пользователь | Список броней текущего пользователя |
| `GET` / `POST` | `/bookings/admin/...` | Админ | Просмотр всех броней, завершение выдачи или отмена |

---

## Запуск тестов

Для локального запуска интеграционных тестов убедитесь, что контейнеры `db` и `redis` запущены, активируйте виртуальное окружение и выполните:

```bash
pytest -v
```
