from qdrant_client.models import VectorParams, Distance
from app.db.qdrant import qdrant, COLLECTION_NAME

def init_qdrant():
    collections = qdrant.get_collections().collections
    names = [c.name for c in collections]

    if COLLECTION_NAME not in names:
        qdrant.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=10,
                distance=Distance.COSINE
            )
        )
        print("Qdrant collection created")
