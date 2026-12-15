"""Tests for plant photo loading."""

from io import BytesIO

import pytest
from PIL import Image

from image_loader import load_image


def make_image(size, mode="RGB", image_format="PNG"):
    """Create an in-memory test photo."""
    buffer = BytesIO()
    Image.new(mode, size).save(buffer, format=image_format)
    return buffer.getvalue()


@pytest.mark.parametrize("image_format", ["JPEG", "PNG", "WEBP"])
def test_supported_formats(image_format):
    """Load all scanner-supported image formats."""
    photo = load_image(make_image((40, 20), image_format=image_format))
    assert photo.mode == "RGB"
    assert photo.size == (40, 20)


def test_resize():
    """Resize large photos while retaining their aspect ratio."""
    assert load_image(make_image((800, 400))).size == (256, 128)


def test_convert_rgb():
    """Convert grayscale and transparent photos to RGB."""
    for mode in ("L", "RGBA"):
        assert load_image(make_image((20, 20), mode)).mode == "RGB"


@pytest.mark.parametrize("data", [b"", b"not an image"])
def test_invalid_image(data):
    """Reject empty and corrupted photos."""
    with pytest.raises(ValueError, match="Invalid image data"):
        load_image(data)


def test_unsupported_format():
    """Reject formats outside the scanner contract."""
    with pytest.raises(ValueError, match="Unsupported image format"):
        load_image(make_image((20, 20), image_format="GIF"))
