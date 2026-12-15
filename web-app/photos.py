"""Store and retrieve plant photos."""

from datetime import datetime

from bson import ObjectId
from bson.binary import Binary

from database import photos_collection


def get_photo(image_id):
    """Look up a saved photo by its ID."""
    if not ObjectId.is_valid(image_id):
        return None
    photo = photos_collection.find_one({"_id": ObjectId(image_id)})
    return photo


def save_photo(image):
    """Save a nonempty photo and return its ID."""
    image_data = image.read()
    if not image_data:
        return None
    photo = {
        "filename": image.filename,
        "image": Binary(image_data),
        "file_type": image.mimetype,
        "date": datetime.now(),
    }
    result = photos_collection.insert_one(photo)
    return str(result.inserted_id)


def delete_photo(image_id):
    """Delete the photo matching the ID."""
    if not ObjectId.is_valid(image_id):
        return None
    result = photos_collection.delete_one({"_id": ObjectId(image_id)})
    return result.deleted_count > 0
