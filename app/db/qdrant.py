from qdrant_client import QdrantClient
from qdrant_client.http import models

qdrant = QdrantClient(
    url="http://localhost:6333"
)

COLLECTION_NAME = "tickets"
