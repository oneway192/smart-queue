import pika

_channel = None


def get_channel():
    global _channel

    if _channel is None:
        connection = pika.BlockingConnection(
            pika.ConnectionParameters(host="localhost")
        )
        _channel = connection.channel()
        _channel.queue_declare(queue="ticket_created")

    return _channel
