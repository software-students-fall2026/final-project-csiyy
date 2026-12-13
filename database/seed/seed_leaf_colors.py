"""Load the leaf color reference data into MongoDB.

Usage:
    python seed_leaf_colors.py

Reads MONGO_URI and MONGO_DBNAME from the environment.
"""

import json
import os
from pathlib import Path

DATA_FILE = Path(__file__).parent / "leaf_colors.json"
COLLECTION_NAME = "leaf_colors"
REQUIRED_FIELDS = ("color", "label", "status", "meaning", "tips")
VALID_STATUSES = ("healthy", "warning", "critical")


def load_leaf_colors(path=DATA_FILE):
    """Read the leaf color entries from a JSON file."""
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def validate_entry(entry):
    """Raise ValueError if an entry is missing fields or has bad values."""
    missing = [field for field in REQUIRED_FIELDS if field not in entry]
    if missing:
        raise ValueError(f"Entry missing fields: {', '.join(missing)}")
    if entry["status"] not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{entry['status']}' for {entry['color']}")
    if not isinstance(entry["tips"], list) or not entry["tips"]:
        raise ValueError(f"Entry {entry['color']} needs at least one tip")


def validate_all(entries):
    """Validate every entry and make sure no color appears twice."""
    seen = set()
    for entry in entries:
        validate_entry(entry)
        if entry["color"] in seen:
            raise ValueError(f"Duplicate color: {entry['color']}")
        seen.add(entry["color"])


def seed(collection, entries):
    """Upsert each entry by color so the script can be run many times."""
    validate_all(entries)
    for entry in entries:
        collection.update_one({"color": entry["color"]}, {"$set": entry}, upsert=True)
    collection.create_index("color", unique=True)
    return len(entries)


def get_collection(uri, db_name):
    """Connect to MongoDB and return the leaf colors collection."""
    from pymongo import MongoClient  # pylint: disable=import-outside-toplevel

    client = MongoClient(uri)
    return client[db_name][COLLECTION_NAME]


def main():
    """Seed the database using settings from the environment."""
    uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGO_DBNAME", "plant_app")
    count = seed(get_collection(uri, db_name), load_leaf_colors())
    print(f"Seeded {count} leaf colors into {db_name}.{COLLECTION_NAME}")


if __name__ == "__main__":
    main()
