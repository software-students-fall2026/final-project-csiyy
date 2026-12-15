"""Configure the MongoDB connection and collections."""

import os

from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise RuntimeError("MONGO_URI is missing from .env")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
client.admin.command("ping")

db = client[os.getenv("MONGO_DB", "final-project")]

photos_collection = db["photos"]
leaf_colors_collection = db["leaf_colors"]
users_collection = db["users"]
results_collection = db["results"]

users_collection.create_index("username", unique=True)
users_collection.create_index("email", unique=True)
results_collection.create_index("image_id", unique=True)
