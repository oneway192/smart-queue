import pika
import json
from datetime import datetime

from app.db.redis import redis_client
from app.db.qdrant import qdrant, COLLECTION_NAME
from app.db.mongo import events_collection
from app.utils.vectorizer import text_to_vector


# Подключение к RabbitMQ
connection = pika.BlockingConnection(
    pika.ConnectionParameters(host="localhost")
)
channel = connection.channel()

channel.queue_declare(queue="ticket_created")


def callback(ch, method, properties, body):
    event = json.loads(body)

    ticket_id = event["ticket_id"]
    title = event["title"]
    description = event["description"]

    # Простейшая логика приоритета
    priority = len(description)

    # Добавляем тикет в Redis очередь
    redis_client.zadd(
        "queue:active",
        {str(ticket_id): priority}
    )

    # Векторизация текста
    text = f"{title} {description}"
    vector = text_to_vector(text)

    # Индексация в Qdrant
    qdrant.upsert(
        collection_name=COLLECTION_NAME,
        points=[
            {
                "id": ticket_id,
                "vector": vector,
                "payload": {
                    "title": title,
                    "description": description
                }
            }
        ]
    )

    # ЛОГ СОБЫТИЯ В MongoDB 
    events_collection.insert_one({
        "ticket_id": ticket_id,
        "event": "ticket_processed",
        "priority": priority,
        "timestamp": datetime.utcnow()
    })

    print(f"[WORKER] Ticket {ticket_id} processed")
    print(f"[WORKER] Priority: {priority}")
    print(f"[WORKER] Indexed in Qdrant and logged in MongoDB")


channel.basic_consume(
    queue="ticket_created",
    on_message_callback=callback,
    auto_ack=True
)

print("Worker started")
channel.start_consuming()
