import os
from datetime import datetime
import pytest
from fastapi.testclient import TestClient


class FakeTicketStore:
    def __init__(self):
        self.data = {}
        self._next_id = 1

    def add(self, ticket):
        if getattr(ticket, "id", None) is None:
            ticket.id = self._next_id
            self._next_id += 1
        if getattr(ticket, "created_at", None) is None:
            ticket.created_at = datetime.utcnow()
        self.data[ticket.id] = ticket
        return ticket

    def get(self, ticket_id):
        return self.data.get(ticket_id)


class FakeSession:
    def __init__(self, store: FakeTicketStore):
        self.store = store

    def add(self, obj):
        self.store.add(obj)

    def commit(self):
        return None

    def refresh(self, obj):
        return None

    def query(self, model):
        return FakeQuery(self.store)

    def close(self):
        return None


class FakeQuery:
    def __init__(self, store: FakeTicketStore):
        self.store = store

    def filter(self, criterion):
        # criterion is usually Ticket.id == ticket_id; try to extract value
        try:
            ticket_id = int(criterion.right.value)
        except Exception:
            ticket_id = int(getattr(criterion, "value", 0))
        return FakeResult(self.store, ticket_id)


class FakeResult:
    def __init__(self, store: FakeTicketStore, ticket_id: int):
        self.store = store
        self.ticket_id = ticket_id

    def first(self):
        return self.store.get(self.ticket_id)


class FakeRedis:
    def __init__(self):
        self.kv = {}
        self.sorted_sets = {}

    def get(self, key):
        return self.kv.get(key)

    def setex(self, key, ttl, value):
        self.kv[key] = value

    def zadd(self, name, mapping):
        sset = self.sorted_sets.setdefault(name, {})
        for member, score in mapping.items():
            sset[member] = score

    def zrevrank(self, name, member):
        sset = self.sorted_sets.get(name, {})
        if member not in sset:
            return None
        sorted_members = sorted(sset.items(), key=lambda item: item[1], reverse=True)
        for idx, (mem, _) in enumerate(sorted_members):
            if mem == member:
                return idx
        return None


class FakeChannel:
    def __init__(self):
        self.published = []

    def basic_publish(self, exchange, routing_key, body):
        self.published.append({"exchange": exchange, "routing_key": routing_key, "body": body})


class FakeEventsCollection(list):
    def find(self, query):
        ticket_id = query.get("ticket_id")
        filtered = [doc for doc in self if doc.get("ticket_id") == ticket_id]
        return FakeCursor(filtered)

    def insert_one(self, doc):
        self.append(doc)
        return None


class FakeCursor(list):
    def sort(self, *args, **kwargs):
        # assume timestamp descending
        return sorted(self, key=lambda doc: doc.get("timestamp") or datetime.min, reverse=True)


class FakeQdrantClient:
    def __init__(self, results=None):
        self._client = self
        self._results = results or []

    def search(self, **kwargs):
        return self._results

    def set_results(self, results):
        self._results = results


class FakeQdrantPoint:
    def __init__(self, pid, score, payload=None):
        self.id = pid
        self.score = score
        self.payload = payload or {}


class FakeNeo4jSession:
    def __init__(self, neighbors=None):
        self.neighbors = neighbors or []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def run(self, *args, **kwargs):
        # MATCH ... RETURN other.id AS id
        return [{"id": n} for n in self.neighbors]


class FakeNeo4jDriver:
    def __init__(self):
        self.session_neighbors = []

    def session(self):
        return FakeNeo4jSession(self.session_neighbors)


@pytest.fixture(scope="session", autouse=True)
def set_env():
    os.environ.setdefault("POSTGRES_DB", "appdb")
    os.environ.setdefault("POSTGRES_USER", "app")
    os.environ.setdefault("POSTGRES_PASSWORD", "secret")
    os.environ.setdefault("POSTGRES_HOST", "127.0.0.1")
    os.environ.setdefault("POSTGRES_PORT", "5432")
    os.environ.setdefault("REDIS_HOST", "127.0.0.1")
    os.environ.setdefault("REDIS_PORT", "6379")
    os.environ.setdefault("REDIS_DB", "0")
    os.environ.setdefault("RABBITMQ_HOST", "127.0.0.1")
    os.environ.setdefault("RABBITMQ_PORT", "5672")
    os.environ.setdefault("RABBITMQ_QUEUE", "ticket_created_test")
    os.environ.setdefault("QDRANT_HOST", "127.0.0.1")
    os.environ.setdefault("QDRANT_PORT", "6333")
    yield


@pytest.fixture
def store():
    return FakeTicketStore()


@pytest.fixture
def fake_session_factory(store):
    return lambda: FakeSession(store)


@pytest.fixture
def fake_redis():
    return FakeRedis()


@pytest.fixture
def fake_channel():
    return FakeChannel()


@pytest.fixture
def fake_events():
    return FakeEventsCollection()


@pytest.fixture
def fake_qdrant():
    return FakeQdrantClient()


@pytest.fixture
def fake_neo4j_driver():
    return FakeNeo4jDriver()


@pytest.fixture(autouse=True)
def patch_dependencies(monkeypatch, fake_session_factory, fake_redis, fake_channel, fake_events, fake_qdrant, fake_neo4j_driver):
    # избегаем реального init_db
    monkeypatch.setattr("app.api.main.init_db", lambda: None)
    # сессия Postgres -> фейковая
    monkeypatch.setattr("app.api.tickets.SessionLocal", fake_session_factory)
    # Redis
    monkeypatch.setattr("app.api.tickets.redis_client", fake_redis)
    # RabbitMQ канал
    monkeypatch.setattr("app.api.tickets.get_channel", lambda: fake_channel)
    # Mongo коллекция
    monkeypatch.setattr("app.api.tickets.events_collection", fake_events)
    # Qdrant
    monkeypatch.setattr("app.api.tickets.qdrant", fake_qdrant)
    # Neo4j
    monkeypatch.setattr("app.api.tickets.driver", fake_neo4j_driver)
    yield


@pytest.fixture
def client():
    from app.api.main import app
    return TestClient(app)

