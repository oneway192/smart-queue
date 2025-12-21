from fastapi import APIRouter
from sqlalchemy.orm import Session
from app.db.postgres import SessionLocal
from app.db.models import Ticket
from app.api.schemas import TicketCreate
from app.db.redis import redis_client
from app.mq.rabbit import get_channel, RABBITMQ_QUEUE
import json
from app.db.qdrant import qdrant, COLLECTION_NAME
from app.utils.vectorizer import text_to_vector
from qdrant_client.http import models
from app.api.schemas import TicketOut
from app.db.mongo import events_collection
from app.db.neo4j import driver

router = APIRouter(prefix="/tickets", tags=["tickets"])

@router.post("/", response_model=TicketOut)
def create_ticket(ticket: TicketCreate):
    db = SessionLocal()

    # 1️⃣ создаём объект БД
    new_ticket = Ticket(
        title=ticket.title,
        description=ticket.description
    )

    # 2️⃣ сохраняем
    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)  # ← ВАЖНО: теперь есть new_ticket.id

    # 3️⃣ отправляем событие
    from app.mq.rabbit import get_channel

    channel = get_channel()
    channel.basic_publish(
        exchange="",
        routing_key=RABBITMQ_QUEUE,
        body=json.dumps({
            "ticket_id": new_ticket.id,
            "title": new_ticket.title,
            "description": new_ticket.description
        })
    )

    db.close()
    return new_ticket


@router.get("/{ticket_id}")
def get_ticket(ticket_id: int):
    cache_key = f"ticket:{ticket_id}"

    cached = redis_client.get(cache_key)
    if cached:
        return {"source": "redis", "ticket": eval(cached)}

    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    db.close()

    if not ticket:
        return {"error": "Ticket not found"}

    ticket_data = {
        "id": ticket.id,
        "title": ticket.title,
        "description": ticket.description,
        "status": ticket.status,
        "priority": ticket.priority,
        "created_at": ticket.created_at.isoformat(),
    }

    redis_client.setex(cache_key, 60, str(ticket_data))

    return {"source": "postgres", "ticket": ticket_data}

@router.get("/{ticket_id}/position")
def get_ticket_position(ticket_id: int):
    rank = redis_client.zrevrank("queue:active", str(ticket_id))
    if rank is None:
        return {"error": "Ticket not in queue"}

    return {"ticket_id": ticket_id, "position": rank + 1}

@router.get("/{ticket_id}/similar")
def similar_tickets(ticket_id: int):
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    db.close()

    if not ticket:
        return {"error": "Ticket not found"}

    vector = text_to_vector(ticket.title + " " + ticket.description)

    try:
        results = qdrant._client.search(
            collection_name=COLLECTION_NAME,
            vector=vector,
            limit=3
        )
    except Exception as e:
        return {"error": f"Qdrant error: {str(e)}"}

    similar = []

    with driver.session() as session:
        for r in results:
            if str(r.id) == str(ticket_id):
                continue

            # Запись связи в Neo4j
            session.run(
                """
                MERGE (t1:Ticket {id: $id1})
                MERGE (t2:Ticket {id: $id2})
                MERGE (t1)-[:SIMILAR]->(t2)
                """,
                id1=ticket_id,
                id2=r.id
            )

            similar.append({
                "id": r.id,
                "score": r.score,
                "payload": r.payload
            })

    return {"similar": similar}


@router.get("/{ticket_id}/events")
def ticket_events(ticket_id: int):
    events = []
    cursor = events_collection.find({"ticket_id": ticket_id}).sort("timestamp", -1)
    for doc in cursor:
        events.append({
            "ticket_id": doc.get("ticket_id"),
            "event": doc.get("event"),
            "priority": doc.get("priority"),
            "timestamp": doc.get("timestamp").isoformat() if doc.get("timestamp") else None,
        })
    return {"events": events}


@router.get("/{ticket_id}/graph")
def ticket_graph(ticket_id: int):
    """
    Возвращает связанные тикеты из Neo4j (ребра SIMILAR).
    """
    with driver.session() as session:
        result = session.run(
            """
            MATCH (t:Ticket {id: $id})-[:SIMILAR]->(other:Ticket)
            RETURN other.id AS id
            """,
            id=ticket_id,
        )
        neighbors = [record["id"] for record in result]

    return {"ticket_id": ticket_id, "similar_ids": neighbors}
