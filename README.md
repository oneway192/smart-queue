# Smart Queue (Multi-DB Microproject)

University microproject demonstrating a smart ticket queue using multiple databases.

## Stack
- PostgreSQL — ticket storage
- Redis — priority queue + cache
- RabbitMQ — async processing
- Qdrant — similar ticket search
- Neo4j (optional) — ticket relations graph

## Idea
Tickets are created via API.
Priority is calculated asynchronously.
Queue is stored in Redis.
Similar tickets are found using vector search.

## MVP Features
- Create ticket
- Get ticket
- Get ticket position in queue
- Find similar tickets
