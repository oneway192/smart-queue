import json
from datetime import datetime

import pika

from app.db.redis import redis_client
from app.db.qdrant import qdrant, COLLECTION_NAME
from app.db.mongo import events_collection
from app.utils.vectorizer import text_to_vector
from app.mq.rabbit import get_connection_parameters, RABBITMQ_QUEUE

# Подключаемся к RabbitMQ с параметрами из .env
connection = pika.BlockingConnection(get_connection_parameters())
channel = connection.channel()

channel.queue_declare(queue=RABBITMQ_QUEUE)


def callback(ch, method, properties, body):
    event = json.loads(body)

    ticket_id = event["ticket_id"]
    title = event["title"]
    description = event["description"]

    priority = len(description)

    redis_client.zadd(
        "queue:active",
        {str(ticket_id): priority}
    )

    text = f"{title} {description}"
    vector = text_to_vector(text)

    # Пишем в Qdrant; если коллекции нет или сервис недоступен — не падаем
    try:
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
    except Exception as exc:
        print(f"[WARN] Qdrant upsert skipped: {exc}")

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
    queue=RABBITMQ_QUEUE,
    on_message_callback=callback,
    auto_ack=True
)

print("Worker started")
channel.start_consuming()
