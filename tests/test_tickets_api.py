import json
from datetime import datetime

import pytest

from app.db.models import Ticket


def test_create_and_get_ticket(client, store, fake_channel, fake_redis):
    # создаем тикет
    res = client.post("/tickets/", json={"title": "hello", "description": "world"})
    assert res.status_code == 200
    created = res.json()
    assert created["title"] == "hello"
    assert "id" in created

    # проверяем, что отправили событие в RabbitMQ (фейк)
    assert len(fake_channel.published) == 1
    published = fake_channel.published[0]
    body = json.loads(published["body"])
    assert body["ticket_id"] == created["id"]

    tid = created["id"]

    # первый запрос — из "postgres" (фейк)
    res = client.get(f"/tickets/{tid}")
    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "postgres"
    assert data["ticket"]["id"] == tid

    # второй запрос должен вернуться из redis кэша
    res = client.get(f"/tickets/{tid}")
    assert res.status_code == 200
    data = res.json()
    assert data["source"] == "redis"
    assert data["ticket"]["id"] == tid


def test_position_with_queue(client, fake_redis, store):
    # добавляем тикет в хранилище вручную
    t = Ticket(title="t1", description="d1")
    store.add(t)
    fake_redis.zadd("queue:active", {str(t.id): 42})

    res = client.get(f"/tickets/{t.id}/position")
    assert res.status_code == 200
    assert res.json()["position"] == 1


def test_position_missing_returns_error(client):
    res = client.get("/tickets/999999/position")
    assert res.status_code == 200
    assert "error" in res.json()


def test_similar_handles_qdrant_error(client, fake_qdrant):
    # заставляем qdrant бросить ошибку
    def failing_search(**kwargs):
        raise Exception("qdrant down")
    fake_qdrant._client.search = failing_search

    res = client.get("/tickets/1/similar")
    assert res.status_code == 200
    assert "error" in res.json()


def test_similar_returns_results(client, store, fake_qdrant, fake_neo4j_driver):
    # подготавливаем тикет в сторе
    ticket = Ticket(title="hello", description="world")
    store.add(ticket)

    # имитируем ответы qdrant
    fake_qdrant.set_results([
        type("Obj", (), {"id": ticket.id, "score": 0.9, "payload": {"title": "hello", "description": "world"}})(),
        type("Obj", (), {"id": ticket.id + 1, "score": 0.8, "payload": {"title": "hi", "description": "earth"}})(),
    ])
    # подготавливаем Neo4j "соседей"
    fake_neo4j_driver.session_neighbors = [ticket.id + 1]

    res = client.get(f"/tickets/{ticket.id}/similar")
    assert res.status_code == 200
    data = res.json()
    assert "similar" in data
    assert any(item["id"] == ticket.id + 1 for item in data["similar"])


def test_events_empty(client):
    res = client.get("/tickets/1/events")
    assert res.status_code == 200
    assert res.json()["events"] == []


def test_events_with_data(client, fake_events):
    fake_events.insert_one({
        "ticket_id": 5,
        "event": "ticket_processed",
        "priority": 10,
        "timestamp": datetime.utcnow(),
    })
    res = client.get("/tickets/5/events")
    assert res.status_code == 200
    events = res.json()["events"]
    assert len(events) == 1
    assert events[0]["event"] == "ticket_processed"


def test_graph(client, fake_neo4j_driver):
    fake_neo4j_driver.session_neighbors = [2, 3]
    res = client.get("/tickets/1/graph")
    assert res.status_code == 200
    data = res.json()
    assert data["similar_ids"] == [2, 3]


@pytest.mark.skip(reason="Интеграция с реальным Qdrant не запускается в CI")
def test_qdrant_integration_placeholder():
    assert True
