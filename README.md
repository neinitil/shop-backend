# СБОРКА — Fullstack E-Commerce & Booking System

Полнофункциональный интернет-магазин электроники и сервисный центр **«Сборка»** с системой двухэтапного онлайн-бронирования товаров без предоплаты, кешированием каталога и административной панелью.

> Проект разработан с акцентом на надежность бэкенда: защиту от состояний гонки (race conditions) при конкурентном выкупе остатков, предотвращение взаимных блокировок (deadlocks) в PostgreSQL и автоматическое управление жизненным циклом броней.

---

## Архитектура и стек технологий

### Backend (`backend/`)
* **Язык и фреймворк:** Python 3.12+, FastAPI, Pydantic v2 (`pydantic-settings`)
* **База данных и ORM:** PostgreSQL 16 (`asyncpg`), SQLAlchemy 2.0 (асинхронный режим), Alembic
* **Кеширование и временные хранилища:** Redis 7 (`redis.asyncio`, пул соединений)
* **Безопасность и почта:** JWT (`PyJWT`), хеширование Argon2 (`pwdlib`), асинхронный SMTP (`aiosmtplib`)
* **Тестирование:** Pytest, `pytest-asyncio`, `HTTPX`

### Frontend (`frontend/`)
* **Стек:** React 19, TypeScript, Vite, Tailwind CSS v4, Axios, React Router, Lucide Icons
* **Продакшен-раздача:** Multi-stage Docker-сборка с Nginx (SPA routing + кеширование статики)

### Инфраструктура
* **Контейнеризация:** Docker и Docker Compose (`db`, `redis`, `backend`, `frontend`)

---

## Ключевые инженерные решения (Backend)

1. **Защита от Race Conditions при бронировании остатков:**
   При создании брони строка товара блокируется пессимистичной блокировкой (`SELECT ... FOR UPDATE`), остаток атомарно уменьшается, а бронь создается в статусе `pending_confirmation` на 15 минут. Это исключает уход остатков в минус (`stock_quantity >= 0`) при одновременных запросах.

2. **Предотвращение Deadlocks и N+1 запросов:**
   * Во всех транзакциях соблюдается строгий канонический порядок захвата блокировок: **сначала `Product` (по возрастанию `id`), затем `Booking`**.
   * Фоновый воркер (запускается в `lifespan` FastAPI каждые 60 секунд) выбирает просроченные брони с помощью `FOR UPDATE SKIP LOCKED` и блокирует связанные товары одним батч-запросом (`ORDER BY id ASC`), возвращая остатки на склад.

3. **Двухэтапная регистрация и подтверждение без мусора в БД:**
   * При регистрации пароль хешируется (Argon2) и сохраняется в Redis с TTL 10 минут вместе с 6-значным кодом (`secrets.randbelow`). В PostgreSQL попадают только подтвержденные пользователи.
   * Проверка кодов защищена от timing-атак через `secrets.compare_digest` и ограничена по количеству попыток.

4. **Кеширование и инвалидация в Redis:**
   * Справочник категорий, информация о магазине (`/store-info`) и страницы каталога кешируются в Redis с автоматической инвалидацией при изменении товаров или остатков.
   * На уровне репозиториев используется `selectinload` для предотвращения проблемы N+1 при сериализации вложенных сущностей.

---

## Структура проекта

```text
shop-backend/
├── backend/
│   ├── alembic/              # Асинхронные миграции БД
│   ├── app/
│   │   ├── api/              # Роутеры (auth, catalog, bookings, store_info) и зависимости
│   │   ├── core/             # Конфигурация, подключение к БД и Redis, JWT/Argon2
│   │   ├── models/           # ORM-модели SQLAlchemy 2.0
│   │   ├── repositories/     # Слой доступа к данным и блокировки
│   │   ├── schemas/          # Pydantic v2 схемы валидации
│   │   └── services/         # Бизнес-логика (BookingService, EmailService, воркер)
│   ├── tests/                # Интеграционные тесты (pytest + httpx)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/               # Фирменный логотип «Сборка»
│   ├── src/
│   │   ├── api/              # Axios-клиент с JWT-интерсептором
│   │   ├── components/       # Navbar, модалки бронирования и редактирования товаров
│   │   ├── context/          # AuthContext (управление сессией)
│   │   └── pages/            # Каталог, авторизация, личный кабинет, админ-панель
│   ├── Dockerfile            # Multi-stage сборка (Node -> Nginx)
│   └── nginx.conf
├── docker-compose.yml
└── .env.example
```

---

## Быстрый запуск (Docker Compose)

### 1. Подготовка переменных окружения
Клонируйте репозиторий и создайте файл `.env` на основе примера:
```bash
git clone https://github.com
cd shop-fullstack
cp .env.example .env
```
*(При незаполненных `SMTP_USER` / `SMTP_PASSWORD` бэкенд работает в режиме `DEV FALLBACK` и выводит 6-значные коды подтверждения прямо в логи контейнера `shop_backend`).*

### 2. Сборка и запуск всех сервисов
```bash
docker compose up -d --build
```

### 3. Применение миграций БД
```bash
docker compose exec backend alembic upgrade head
```

### 4. Доступ к приложению
* **Витрина магазина (Frontend):** http://localhost:3000
* **Интерактивная документация API (Swagger):** http://localhost:8000/docs
* **Проверка здоровья сервиса:** http://localhost:8000/health

### Назначение прав администратора
После регистрации первого пользователя через интерфейс сайта выдать ему права администратора можно командой:
```bash
docker compose exec db psql -U shop_user -d shop_db -c "UPDATE users SET is_admin = true WHERE email = 'your@email.com';"
```

---

## Запуск тестов

Для запуска интеграционных тестов (используют реальную PostgreSQL и Redis с очисткой состояния перед каждым тестом):
```bash
cd backend
pytest -v
```
