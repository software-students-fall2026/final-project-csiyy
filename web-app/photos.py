"""Store and retrieve plant photos."""

from datetime import datetime
from io import BytesIO

from bson import ObjectId
from bson.binary import Binary
from PIL import Image
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

from database import photos_collection

MAX_PHOTO_BYTES = 10 * 1024 * 1024
MAX_PHOTO_PIXELS = 20_000_000
PHOTO_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def get_photo(image_id, owner_id, projection=None):
    """Look up a photo that belongs to the signed-in user."""
    if not ObjectId.is_valid(image_id):
        return None
    return photos_collection.find_one(
        {"_id": ObjectId(image_id), "owner_id": owner_id}, projection
    )


def _read_photo(image):
    """Read a size-limited upload and verify its decoded image format."""
    image_data = image.stream.read(MAX_PHOTO_BYTES + 1)
    if not image_data:
        raise BadRequest("Empty image")
    if len(image_data) > MAX_PHOTO_BYTES:
        raise RequestEntityTooLarge

    try:
        with Image.open(BytesIO(image_data), formats=tuple(PHOTO_TYPES)) as decoded:
            if decoded.width * decoded.height > MAX_PHOTO_PIXELS:
                raise BadRequest("Image is too large in pixels")
            decoded.load()
            file_type = PHOTO_TYPES[decoded.format]
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise BadRequest("Upload a valid JPEG, PNG, or WebP image") from error

    return image_data, file_type


def save_photo(image, owner_id):
    """Validate and save a photo with its owner."""
    image_data, file_type = _read_photo(image)
    photo = {
        "filename": image.filename,
        "image": Binary(image_data),
        "file_type": file_type,
        "date": datetime.now(),
        "owner_id": owner_id,
    }
    result = photos_collection.insert_one(photo)
    return str(result.inserted_id)


def delete_photo(image_id, owner_id):
    """Delete a photo only if it belongs to the signed-in user."""
    if not ObjectId.is_valid(image_id):
        return None
    result = photos_collection.delete_one(
        {"_id": ObjectId(image_id), "owner_id": owner_id}
    )
    return result.deleted_count > 0
