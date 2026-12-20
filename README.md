# Marketplace API

REST API маркетплейса на **FastAPI** и **PostgreSQL** с полностью асинхронным стеком (`async/await`), слоистой архитектурой, JWT-аутентификацией (access + refresh токены), загрузкой изображений товаров в S3-совместимое хранилище (Yandex Object Storage / MinIO) и интеграцией с API курсов валют ЦБ РФ через паттерн Adapter.

## Стек и возможности

- **Python 3.12**, **FastAPI**, **Uvicorn**
- **SQLAlchemy 2.0 (async)** + **asyncpg** + **PostgreSQL**
- **Pydantic v2** и **pydantic-settings** для валидации данных и конфигурации
- **Безопасность:** хеширование паролей через `bcrypt`, JWT (`access_token` + `refresh_token`), `CORSMiddleware`, защита эндпоинтов и проверка прав владельца через `Depends()`
- **Наблюдаемость и ошибки:** кастомные исключения (`AppException`), единый формат ошибок с `RequestId`, HTTP middleware логирования всех запросов с `request_id` и заголовком `X-Request-ID`
- **Интеграции (паттерн Adapter):**
  - S3-хранилище (`boto3` / Yandex Object Storage / MinIO) для загрузки, выдачи presigned URL и удаления фото товаров
  - API курсов валют ЦБ РФ (`httpx.AsyncClient`) для пересчёта цены товара в любую поддерживаемую валюту
- **Бизнес-логика заказов:** проверка и атомарное списание остатков `stock`, расчёт скидки (10% при сумме от 5000 ₽) и доставки (500 ₽, бесплатно от 3000 ₽), возврат остатков при отмене или удалении заказа
- **Пагинация и фильтрация** (`limit`, `offset` и фильтры) для списочных `GET`-запросов
- **Деплой:** `Dockerfile` и `compose.yaml` (PostgreSQL + MinIO + API)

## Архитектура проекта

Слоистая архитектура `Router → Service → Repository → DB` (вся бизнес-логика в сервисах, вся работа с БД в репозиториях, все зависимости через `Depends()`):

```text
app/
├── adapters/
│   ├── currency/       # CurrencyRateAdapter, CBRCurrencyAdapter (ЦБ РФ)
│   └── file_storage/   # FileStorageAdapter, S3FileStorageAdapter (Yandex S3 / MinIO)
├── api/v1/             # Роутеры FastAPI (users, products, reviews, orders)
├── core/               # config, database, security, depends, exceptions, handlers, middleware
├── models/             # SQLAlchemy-модели (users, products, orders, order_items, reviews, enums)
├── repositories/       # Инкапсуляция работы с БД
├── schemas/            # Pydantic-схемы запросов и ответов
├── services/           # Бизнес-логика
└── main.py             # Точка входа приложения
```

### Связи между сущностями

- `Order` → `User` (`user_id`, many-to-one)
- `OrderItem` → `Order` (`order_id`, many-to-one, cascade delete) и `Product` (`product_id`, many-to-one)
- `Review` → `User` (`user_id`, many-to-one) и `Product` (`product_id`, many-to-one; уникальная пара `user_id + product_id`)

## Переменные окружения

Скопируйте `.env.example` в `.env` и заполните значения (описание всех переменных приведено в `.env.example`):

| Переменная | Описание |
| --- | --- |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | Параметры подключения к PostgreSQL |
| `SECRET_KEY` | Секретный ключ для подписи JWT (минимум 32 символа) |
| `TOKEN_LIFETIME_MINUTES` | Время жизни `access_token` в минутах |
| `REFRESH_TOKEN_LIFETIME_DAYS` | Время жизни `refresh_token` в днях |
| `TOKEN_ALGORITHM` | Алгоритм подписи JWT (`HS256`) |
| `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET`, `S3_REGION` | Настройки S3 / Yandex Object Storage / MinIO |
| `CBR_API_URL`, `CBR_TIMEOUT_SECONDS` | URL и таймаут API курсов валют ЦБ РФ |
| `CORS_ORIGINS` | JSON-массив разрешённых origins (например, `["http://localhost:3000"]`) |

## Запуск проекта

### Вариант 1: Docker Compose (полный стек: PostgreSQL + MinIO + API)

```bash
docker compose up --build
```

После запуска:
- **API / Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc
- **MinIO Console:** http://127.0.0.1:9001 (`minioadmin` / `minioadmin`)

Бакет S3 создаётся автоматически сервисом `minio-init`, а таблицы БД создаются при старте API.

### Вариант 2: Локальный запуск

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# заполните .env своими настройками локальной PostgreSQL и S3
uvicorn main:app --app-dir app --host 127.0.0.1 --port 8000 --reload
```

Документация Swagger UI будет доступна по адресу http://127.0.0.1:8000/docs.

## Эндпоинты API

### Auth & Users
- `POST /auth/register` — регистрация пользователя
- `POST /auth/login` — вход (возвращает `access_token` и `refresh_token`)
- `POST /auth/refresh` — обновление пары токенов по `refresh_token`
- `GET /auth/me` — данные текущего пользователя *(JWT)*
- `GET /users`, `GET /users/{user_id}` — список и профиль пользователя *(JWT)*
- `PUT /users/{user_id}`, `DELETE /users/{user_id}` — изменение и удаление своего аккаунта *(JWT + владелец)*

### Products, S3 и курсы ЦБ РФ
- `GET /products` — список товаров (фильтры: `category`, `min_price`, `max_price`, `search`, пагинация: `limit`, `offset`)
- `GET /products/{product_id}` — карточка товара
- `POST /products`, `PUT /products/{product_id}`, `DELETE /products/{product_id}` — управление товарами *(JWT)*
- `POST /products/{product_id}/image` — загрузка фото товара в S3 (`jpg`/`jpeg`/`png`/`webp`, до 5 МБ) *(JWT)*
- `GET /products/{product_id}/image` — получение presigned URL на фото товара
- `DELETE /products/{product_id}/image` — удаление фото товара из S3 *(JWT)*
- `GET /products/{product_id}/price?currency=USD` — цена товара в выбранной валюте по курсу ЦБ РФ

### Reviews
- `GET /products/{product_id}/reviews` — отзывы к товару (фильтры: `min_rating`, `max_rating`, пагинация: `limit`, `offset`)
- `GET /reviews/{review_id}` — получить отзыв
- `POST /products/{product_id}/reviews` — оставить отзыв (1 отзыв от пользователя на товар) *(JWT)*
- `PUT /reviews/{review_id}`, `DELETE /reviews/{review_id}` — редактирование и удаление своего отзыва *(JWT + автор)*

### Orders
- `POST /orders` — оформление заказа с проверкой/списанием остатков и расчётом скидки и доставки *(JWT)*
- `GET /orders` — список своих заказов (фильтр: `status`, пагинация: `limit`, `offset`) *(JWT)*
- `GET /orders/{order_id}` — детали своего заказа с позициями `items` *(JWT + владелец)*
- `PUT /orders/{order_id}` — обновление статуса/адреса (при `cancelled` остатки возвращаются на склад) *(JWT + владелец)*
- `DELETE /orders/{order_id}` — удаление заказа с возвратом остатков *(JWT + владелец)*

## Примеры запросов

### 1. Регистрация и вход
```bash
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "alex", "email": "alex@example.com", "password": "Password123"}'

curl -X POST http://127.0.0.1:8000/auth/login \
  -d "username=alex&password=Password123"
```

### 2. Создание товара, загрузка фото и пересчёт цены через ЦБ РФ
```bash
curl -X POST http://127.0.0.1:8000/products \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name": "Наушники", "description": "ANC", "category": "audio", "price": "6000.00", "stock": 10}'

curl -X POST http://127.0.0.1:8000/products/1/image \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -F "file=@photo.png"

curl "http://127.0.0.1:8000/products/1/price?currency=USD"
```

### 3. Оформление заказа
```bash
curl -X POST http://127.0.0.1:8000/orders \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"address": "ул. Пушкина, д. 1", "items": [{"product_id": 1, "quantity": 2}]}'
```

### Единый формат ошибок
```json
{
  "error": {
    "ErrorCode": "INSUFFICIENT_STOCK",
    "ErrorMessage": "Недостаточно товара на складе",
    "ErrorField": "items",
    "ErrorContext": {
      "product_id": 1,
      "available": 3,
      "requested": 10
    },
    "RequestId": "d476e647-dd5d-4fa9-9d34-42a1a7e9ab81"
  }
}
```
