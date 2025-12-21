from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")

mongo_db = client.smart_queue
events_collection = mongo_db.events
