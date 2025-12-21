import os
from dotenv import load_dotenv
import pika

_channel = None

# Загружаем переменные окружения
load_dotenv()

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD")
RABBITMQ_QUEUE = os.getenv("RABBITMQ_QUEUE", "ticket_created")


def get_connection_parameters():
    credentials = None
    if RABBITMQ_USER and RABBITMQ_PASSWORD:
        credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASSWORD)

    params_kwargs = {
        "host": RABBITMQ_HOST,
        "port": RABBITMQ_PORT,
    }

    if credentials:
        params_kwargs["credentials"] = credentials

    return pika.ConnectionParameters(**params_kwargs)


def get_channel():
    global _channel

    if _channel is None:
        connection = pika.BlockingConnection(get_connection_parameters())
        _channel = connection.channel()
        _channel.queue_declare(queue=RABBITMQ_QUEUE)

    return _channel
