# Smart Queue

Очередь задач (тикетов) с API на FastAPI, обработчиком событий в фоне и несколькими сервисами хранения: Postgres, Redis, MongoDB, Qdrant и Neo4j. Коммуникация между API и воркером идет через RabbitMQ.

## Идея
- API принимает тикеты, сохраняет их в Postgres и кладет в очередь RabbitMQ.
- Воркер забирает события из очереди, рассчитывает приоритет, пишет в Redis (активная очередь), индексирует в Qdrant, логирует события в MongoDB и создает связи похожести в Neo4j.
- Клиент может получать тикет, позицию в очереди и похожие тикеты.

## Технологии
- FastAPI + Uvicorn
- SQLAlchemy + PostgreSQL
- Redis (sorted sets) для очереди
- RabbitMQ для обмена событиями
- Qdrant для поиска похожих тикетов
- MongoDB для логов событий
- Neo4j для графа похожести
- python-dotenv для конфигурации через `.env`

## Архитектура
```
Client (HTTP/Swagger)
        |
        v
FastAPI (app/api)
        |
        +--> PostgreSQL (tickets)
        +--> Redis (active queue cache)
        +--> RabbitMQ (ticket_created events)
                |
                v
             Worker (app/worker)
                +--> Qdrant (vector search)
                +--> MongoDB (event log)
                +--> Neo4j (similarity graph)
```

## Структура
```
app/
  api/
    main.py        # запуск FastAPI, init_db/init_qdrant
    tickets.py     # эндпоинты тикетов
    schemas.py     # Pydantic-схемы
  db/
    postgres.py    # Postgres (SQLAlchemy engine/session)
    models.py      # модели Ticket
    redis.py       # Redis client
    mongo.py       # MongoDB client
    qdrant.py      # Qdrant client/config
    neo4j.py       # Neo4j driver
    init_db.py     # создание таблиц
    init_qdrant.py # создание коллекции Qdrant
  mq/
    rabbit.py      # подключение к RabbitMQ
  worker/
    worker.py      # фоновый потребитель очереди
  utils/
    vectorizer.py  # преобразование текста в вектор
scripts/
  run_api.py       # запуск uvicorn app.api.main:app
  check_services.py# проверка доступности сервисов через .env
.env.example       # пример настроек
```

## Конфигурация
Создайте `.env` на основе `.env.example`. Для удаленных сервисов уже проставлены хосты `zorin.space`. Важные переменные:
- `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`, `REDIS_PASSWORD`
- `MONGO_HOST`, `MONGO_PORT`, `MONGO_DB`, `MONGO_USER`, `MONGO_PASSWORD`, `MONGO_AUTH_SOURCE`
- `QDRANT_HOST`, `QDRANT_PORT`, `QDRANT_COLLECTION`, `QDRANT_VECTOR_SIZE`, `QDRANT_API_KEY`
- `NEO4J_HOST`, `NEO4J_PORT`, `NEO4J_USER`, `NEO4J_PASSWORD`
- `RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_USER`, `RABBITMQ_PASSWORD`, `RABBITMQ_QUEUE`

Если Qdrant временно недоступен, можно закомментировать вызов `init_qdrant()` в `app/api/main.py` или обернуть его в try/except, чтобы API стартовал.

## Запуск
1) Установка зависимостей:
```
python -m venv venv
venv\Scripts\activate
pip install -r app/requirements.txt
```
2) Проверка сервисов по `.env` (опционально):
```
python scripts/check_services.py
```
3) Запуск API:
```
python scripts/run_api.py
```
Swagger: http://127.0.0.1:8000/docs
UI: http://localhost:8000/
4) Запуск воркера:
```
python -m app.worker.worker
```

## Эндпоинты
- `POST /tickets/` — создать тикет (title, description); сохраняет в Postgres, публикует событие в RabbitMQ.
- `GET /tickets/{ticket_id}` — получить тикет; сначала ищет в Redis, затем в Postgres.
- `GET /tickets/{ticket_id}/position` — позиция тикета в очереди (Redis sorted set).
- `GET /tickets/{ticket_id}/similar` — похожие тикеты через Qdrant; создает связи в Neo4j.

