"""Process pending plant analysis jobs stored in MongoDB."""

import logging
import os
import time
from datetime import datetime, timezone

from pymongo import MongoClient
from pymongo.errors import PyMongoError

from analysis import analyze_image

POLL_INTERVAL = 2

LOGGER = logging.getLogger(__name__)


def process_next(database):
    """Find and process one pending plant analysis job."""
    results = database["results"]
    photos = database["photos"]

    # Retrieve the oldest pending analysis.
    job = results.find_one(
        {"status": "pending"},
        sort=[("created_at", 1)],
    )

    if job is None:
        return False

    # Retrieve the photo associated with this analysis.
    photo = photos.find_one({"_id": job["image_id"]})

    try:
        if photo is None:
            raise ValueError("Photo not found")

        analysis = analyze_image(photo["image"])

        update = {
            "status": "done",
            "leaf_color": analysis["dominant_color"],
            "base_color": analysis.get("base_color", analysis["dominant_color"]),
            "patterns": analysis.get("patterns", []),
            "additional_colors": analysis.get("additional_colors", []),
        }

    except (ValueError, KeyError, TypeError, OSError) as error:
        update = {
            "status": "failed",
            "leaf_color": None,
            "error": str(error),
        }

    update["updated_at"] = datetime.now(timezone.utc)

    # Only update the result if it is still pending.
    results.update_one(
        {"_id": job["_id"], "status": "pending"},
        {"$set": update},
    )

    LOGGER.info(
        "Analysis %s: %s",
        job["image_id"],
        update["status"],
    )

    return True


def run_worker(database):
    """Continuously check MongoDB for pending analysis jobs."""
    LOGGER.info("ML worker started")

    while True:
        try:
            processed = process_next(database)

            if not processed:
                time.sleep(POLL_INTERVAL)

        except PyMongoError:
            LOGGER.exception("Database operation failed")
            time.sleep(POLL_INTERVAL)


def main():
    """Connect to MongoDB and start the analysis worker."""
    logging.basicConfig(level=logging.INFO)

    uri = os.getenv("MONGO_URI")

    if not uri:
        raise RuntimeError("MONGO_URI is missing")

    db_name = os.getenv("MONGO_DB", "final-project")

    with MongoClient(uri, serverSelectionTimeoutMS=5000) as client:
        run_worker(client[db_name])


if __name__ == "__main__":
    main()
