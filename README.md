# Smart Queue

Очередь задач (тикетов) с API на FastAPI, фоновой обработкой и несколькими сервисами хранения: Postgres, Redis, MongoDB, Qdrant и Neo4j. Коммуникация между API и воркером идет через RabbitMQ.

## Идея
- API принимает тикеты, сохраняет их в Postgres и кладет в очередь RabbitMQ.
- Воркер забирает события, рассчитывает приоритет, пишет в Redis (активная очередь), индексирует в Qdrant, логирует события в MongoDB и создает связи похожести в Neo4j.
- Клиент может получать тикет, позицию в очереди, похожие тикеты, события и связи.

## Технологии
- FastAPI + Uvicorn
- SQLAlchemy + PostgreSQL
- Redis (sorted sets) для очереди/кэша
- RabbitMQ для обмена событиями
- Qdrant для поиска похожих
- MongoDB для лога событий
- Neo4j для графа похожести
- python-dotenv для конфигурации через `.env`
- Pytest для автотестов

## Архитектура
```
Client (HTTP/Swagger/UI)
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
    tickets.py     # эндпоинты тикетов, похожие, события, граф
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
web/
  index.html       # простое UI для ручных запросов
tests/
  conftest.py      # фейковые зависимости (Postgres/Redis/RabbitMQ/Mongo/Qdrant/Neo4j)
  test_tickets_api.py # тесты API/очереди/событий/графа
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

Если Qdrant временно недоступен, оставьте `init_qdrant()` закомментированным или оберните в try/except в `app/api/main.py`, чтобы API стартовал.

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
UI: http://127.0.0.1:8000/ (index.html)
4) Запуск воркера:
```
python -m app.worker.worker
```

## Эндпоинты
- `POST /tickets/` — создать тикет (title, description); сохраняет в Postgres, публикует событие в RabbitMQ.
- `GET /tickets/{ticket_id}` — получить тикет; сначала ищет в Redis, затем в Postgres.
- `GET /tickets/{ticket_id}/position` — позиция тикета в очереди (Redis sorted set).
- `GET /tickets/{ticket_id}/similar` — похожие тикеты через Qdrant; создает связи в Neo4j.
- `GET /tickets/{ticket_id}/events` — события из MongoDB по тикету.
- `GET /tickets/{ticket_id}/graph` — связанные тикеты из Neo4j (SIMILAR).

## Тесты
Тесты используют pytest и фейковые зависимости — реальные сервисы не требуются.
```
pip install pytest
python -m pytest -q
```
`tests/conftest.py` подменяет Postgres/Redis/RabbitMQ/Mongo/Qdrant/Neo4j фейками; есть пропущенный тест-заглушка для реальной интеграции Qdrant.

## Примечания
- При недоступном Qdrant все функции, завязанные на него, будут падать; остальные сервисы (Postgres/Redis/RabbitMQ/Mongo/Neo4j) продолжат работать.