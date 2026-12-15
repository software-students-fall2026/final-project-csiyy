"""Load and resize plant photos for future color analysis."""

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError


def load_image(image_data):
    """Decode a photo as RGB and limit its longest side to 256 pixels."""
    try:
        with Image.open(BytesIO(image_data)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValueError("Unsupported image format")
            photo = ImageOps.exif_transpose(image).convert("RGB")
            photo.thumbnail((256, 256))
            return photo
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Invalid image data") from error
