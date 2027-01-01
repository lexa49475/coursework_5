# Трекер привычек

Курсовой проект на Django REST Framework: пользователи, привычки, публичный
список, Telegram-напоминания через Celery и Redis.

## Стек

- Python 3.12+
- Django, Django REST Framework
- PostgreSQL
- JWT (`djangorestframework-simplejwt`)
- Celery, Redis, django-celery-beat
- drf-spectacular (Swagger/ReDoc)
- CORS (`django-cors-headers`)

## Требования

- Python 3.12 или новее
- Poetry
- PostgreSQL
- Redis
- Telegram-бот

## Запуск проекта

### 1. Клонировать репозиторий

```bash
git clone https://github.com/lexa49475/coursework_5.git
cd coursework_5
```

### 2. Создать базу и пользователя PostgreSQL

```bash
psql -d postgres -c "CREATE ROLE coursework_5 WITH LOGIN PASSWORD 'coursework_5' CREATEDB;"
psql -d postgres -c "CREATE DATABASE coursework_5 OWNER coursework_5;"
```

Если роль или база уже существуют, эти команды пропустите.

### 3. Настроить окружение

```bash
cp .env.template .env
```

Заполните `.env`:

- `SECRET_KEY` — секретный ключ Django;
- `TELEGRAM_BOT_TOKEN` — токен Telegram-бота;
- при необходимости — параметры базы, Redis и CORS.

В `.env.template` перечислены все переменные:

```env
SECRET_KEY=change-me
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=coursework_5
DB_USER=coursework_5
DB_PASSWORD=coursework_5
DB_HOST=127.0.0.1
DB_PORT=5432

CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

TELEGRAM_BOT_TOKEN=
```

### 4. Установить зависимости и выполнить миграции

```bash
poetry install
poetry run python manage.py migrate
poetry run python manage.py createsuperuser
```

Суперпользователь создаётся по email.

### 5. Создать Telegram-бота

1. В Telegram откройте `@BotFather` и выполните `/newbot`.
2. Полученный токен запишите в `TELEGRAM_BOT_TOKEN` в `.env`.
3. Напишите боту `/start`.
4. Получите `chat_id` пользователя через `@userinfobot` или другим способом.
5. Привяжите чат к пользователю через API:

```http
POST /api/telegram/link/
Authorization: Bearer <access_token>
Content-Type: application/json

{"chat_id": 123456789}
```

### 6. Создать периодическую задачу

Расписание хранится в базе, поэтому после первого запуска нужно один раз
создать задачу в админке.

Запустите сервер:

```bash
poetry run python manage.py runserver
```

Войдите в `/admin/`, затем:

`Django Celery Beat` → `Periodic tasks` → `Add`

Заполните:

- **Name:** `send-habit-reminder`
- **Task:** `telegram.tasks.send_habit_reminder`
- **Interval:** `every 1 minute`
- **Enabled:** включена

Интервал можно создать прямо в форме задачи. Без этой записи Beat не будет
запускать отправку напоминаний.

### 7. Запустить Redis, worker, beat и сервер

Redis должен быть запущен, например:

```bash
redis-server
```

В отдельных терминалах:

```bash
poetry run celery -A config worker -l info
poetry run celery -A config beat -l info
poetry run python manage.py runserver
```

## API

| Метод | Эндпоинт | Доступ |
|---|---|---|
| `POST` | `/api/users/` | Регистрация, без токена |
| `POST` | `/api/token/` | Получение access и refresh |
| `POST` | `/api/token/refresh/` | Обновление access |
| `GET` | `/api/habits/` | Только свои привычки |
| `POST` | `/api/habits/` | Создание своей привычки |
| `GET` | `/api/habits/{id}/` | Только своя привычка |
| `PATCH` | `/api/habits/{id}/` | Изменение своей привычки |
| `DELETE` | `/api/habits/{id}/` | Удаление своей привычки |
| `GET` | `/api/habits/public/` | Публичные привычки, без токена |
| `POST` | `/api/telegram/link/` | Привязка Telegram-чата |

Личные эндпоинты требуют заголовок:

```http
Authorization: Bearer <access_token>
```

Чужая привычка на личном эндпоинте возвращает `404`.

### Пагинация

Список привычек и публичный список используют `LimitOffsetPagination`:

```http
GET /api/habits/?limit=5&offset=0
```

По умолчанию возвращается 5 записей. В ответе есть `count`, `results`,
`next` и `previous`.

### Пример создания привычки

```http
POST /api/habits/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "place": "Дом",
  "time": "08:30",
  "action": "Прочитать 10 страниц",
  "is_pleasant": false,
  "related_habit": null,
  "periodicity": 1,
  "reward": "Кофе",
  "duration": 120,
  "is_public": false
}
```

## Документация

- Swagger: `/swagger/`
- ReDoc: `/redoc/`
- OpenAPI-схема: `/schema/`

## Тесты и проверки

```bash
poetry run python manage.py check
poetry run coverage run manage.py test
poetry run coverage report
```

`.coveragerc` требует минимум 80% покрытия по приложениям `habits`, `telegram`
и `users`. Миграции и сами тесты в расчёт не входят.

Проверка стиля:

```bash
poetry run flake8 config habits telegram users manage.py
poetry run black --check config habits telegram users manage.py
poetry run isort --check-only config habits telegram users manage.py
```
