"""Store and retrieve plant analysis results."""

from datetime import datetime, timezone

from bson import ObjectId

from database import results_collection

VALID_LEAF_COLORS = {
    "dark_green",
    "pale_green",
    "yellow",
    "brown",
    "brown_tips",
    "black_spots",
}


def create_result(image_id):
    """Create a pending analysis result for an uploaded photo."""
    if not ObjectId.is_valid(image_id):
        return False

    now = datetime.now(timezone.utc)

    results_collection.update_one(
        {"image_id": ObjectId(image_id)},
        {
            "$setOnInsert": {
                "status": "pending",
                "leaf_color": None,
                "created_at": now,
                "updated_at": now,
            }
        },
        upsert=True,
    )

    return True


def get_result(image_id):
    """Retrieve an analysis result using its photo ID."""
    if not ObjectId.is_valid(image_id):
        return None

    return results_collection.find_one({"image_id": ObjectId(image_id)})


def complete_result(image_id, leaf_color):
    """Store the detected leaf color and mark analysis as done."""
    if not ObjectId.is_valid(image_id):
        return False

    if leaf_color not in VALID_LEAF_COLORS:
        return False

    result = results_collection.update_one(
        {
            "image_id": ObjectId(image_id),
            "status": "pending",
        },
        {
            "$set": {
                "status": "done",
                "leaf_color": leaf_color,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    return result.matched_count > 0


def fail_result(image_id, error_message):
    """Mark an unsuccessful plant analysis as failed."""
    if not ObjectId.is_valid(image_id):
        return False

    result = results_collection.update_one(
        {
            "image_id": ObjectId(image_id),
            "status": "pending",
        },
        {
            "$set": {
                "status": "failed",
                "error": error_message,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    return result.matched_count > 0


def delete_result(image_id):
    """Delete the analysis result associated with a photo."""
    if not ObjectId.is_valid(image_id):
        return False

    result = results_collection.delete_one({"image_id": ObjectId(image_id)})

    return result.deleted_count > 0
