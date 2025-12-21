import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.http import models

# Загружаем переменные окружения
load_dotenv()

QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = os.getenv("QDRANT_PORT", "6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "tickets")
VECTOR_SIZE = int(os.getenv("QDRANT_VECTOR_SIZE", "64"))

qdrant_kwargs = {
    "url": f"http://{QDRANT_HOST}:{QDRANT_PORT}",
}

if QDRANT_API_KEY:
    qdrant_kwargs["api_key"] = QDRANT_API_KEY

qdrant = QdrantClient(**qdrant_kwargs)
