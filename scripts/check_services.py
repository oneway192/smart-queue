import redis
from pymongo import MongoClient
from qdrant_client import QdrantClient
from neo4j import GraphDatabase
import psycopg2

print("Checking services...")

# Redis
redis.Redis(host="localhost", port=6379).ping()
print("✔ Redis")

# MongoDB
MongoClient("mongodb://localhost:27017").admin.command("ping")
print("✔ MongoDB")

# Qdrant
QdrantClient(host="localhost", port=6333).get_collections()
print("✔ Qdrant")

# Neo4j
GraphDatabase.driver(
    "bolt://localhost:7687",
    auth=("neo4j", "password")
).verify_connectivity()
print("✔ Neo4j")

# Postgres
psycopg2.connect(
    dbname="smart_queue",
    user="postgres",
    password="postgres",
    host="localhost",
    port=5432
)
print("✔ Postgres")

print("All services are OK ✅")
