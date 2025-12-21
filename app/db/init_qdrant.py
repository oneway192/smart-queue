import logging

from qdrant_client.models import VectorParams, Distance
from qdrant_client.http.exceptions import UnexpectedResponse
from app.db.qdrant import qdrant, COLLECTION_NAME, VECTOR_SIZE

def init_qdrant():
    try:
        collections = qdrant.get_collections().collections
        names = [c.name for c in collections]
    except Exception as exc:
        logging.error("Не удалось получить список коллекций Qdrant: %s", exc)
        raise

    if COLLECTION_NAME in names:
        return

    try:
        qdrant.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE
            )
        )
        print("Qdrant collection created")
    except UnexpectedResponse as exc:
        logging.error("Ошибка создания коллекции Qdrant: %s", exc)
        raise
