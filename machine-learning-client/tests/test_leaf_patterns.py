"""Test spatial discoloration detection using synthetic images."""

from io import BytesIO

from PIL import Image, ImageDraw
import pytest

from analysis import analyze_image
from leaf_patterns import detect_leaf_pattern

GREEN = (40, 100, 35)
BROWN = (135, 80, 35)
BLACK = (15, 15, 15)


def create_leaf():
    """Create a green leaf region with a white background."""
    image = Image.new("RGB", (100, 100), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 79, 79), fill=GREEN)
    return image


def encode(image):
    """Convert an image into PNG bytes."""
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_healthy_leaf():
    """A solid green leaf has no discoloration pattern."""
    assert detect_leaf_pattern(create_leaf()) is None


def test_brown_tips():
    """Detect brown discoloration along the leaf boundary."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 79, 29), fill=BROWN)

    assert detect_leaf_pattern(image) == "brown_tips"


def test_black_spots():
    """Detect black spots surrounded by green tissue."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)
    draw.ellipse((40, 40, 52, 52), fill=BLACK)
    draw.ellipse((60, 55, 70, 65), fill=BLACK)

    assert detect_leaf_pattern(image) == "black_spots"


def test_black_background():
    """Do not mistake an external black background for spots."""
    image = Image.new("RGB", (100, 100), BLACK)
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 79, 79), fill=GREEN)

    assert detect_leaf_pattern(image) is None


def test_entirely_brown_leaf():
    """An entirely brown leaf is not a brown-tip pattern."""
    image = Image.new("RGB", (100, 100), BROWN)

    assert detect_leaf_pattern(image) is None


def test_brown_interior():
    """Do not classify internal brown patches as brown tips."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)
    draw.rectangle((40, 40, 59, 59), fill=BROWN)

    assert detect_leaf_pattern(image) is None


def test_tiny_black_spot():
    """Ignore isolated dark pixels."""
    image = create_leaf()
    image.putpixel((50, 50), BLACK)

    assert detect_leaf_pattern(image) is None


@pytest.mark.parametrize("color", ["white", "black", "blue"])
def test_no_leaf_tissue(color):
    """Images without recognized leaf tissue have no pattern."""
    image = Image.new("RGB", (100, 100), color)

    assert detect_leaf_pattern(image) is None


def test_analyze_brown_tips():
    """Verify the final ML result prioritizes brown tips."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 79, 29), fill=BROWN)

    result = analyze_image(encode(image))

    assert result["dominant_color"] == "brown_tips"


def test_analyze_black_spots():
    """Verify the final ML result prioritizes black spots."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)
    draw.ellipse((40, 40, 55, 55), fill=BLACK)

    result = analyze_image(encode(image))

    assert result["dominant_color"] == "black_spots"


def test_scattered_dark_pixels():
    """Ignore scattered dark pixels that do not form spots."""
    image = create_leaf()

    for x in range(25, 75, 5):
        for y in range(25, 75, 5):
            image.putpixel((x, y), BLACK)

    assert detect_leaf_pattern(image) is None


def test_dark_region_in_brown_background():
    """Ignore dark regions surrounded by non-green tissue."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)

    draw.rectangle((30, 30, 65, 65), fill=BROWN)
    draw.rectangle((40, 40, 52, 52), fill=BLACK)

    assert detect_leaf_pattern(image) is None


def test_brown_background_touches_leaf():
    """Avoid identifying nearby brown objects as leaf tips."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)

    draw.rectangle((79, 79, 99, 99), fill=BROWN)

    assert detect_leaf_pattern(image) is None


def test_healthy_variegated_leaf():
    """Natural yellow-green patterns are not dark spots."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)

    draw.ellipse((25, 25, 45, 45), fill=(180, 210, 60))
    draw.ellipse((50, 50, 70, 70), fill=(170, 200, 50))

    assert detect_leaf_pattern(image) is None


def test_dark_green_shadows():
    """Do not mistake dark green shadows for black spots."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)

    draw.ellipse((40, 40, 55, 55), fill=(14, 37, 2))

    assert detect_leaf_pattern(image) is None


def test_dark_leaf_stripes():
    """Do not mistake elongated markings for black spots."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)

    draw.rectangle((30, 25, 33, 70), fill=BLACK)
    draw.rectangle((45, 25, 48, 70), fill=BLACK)
    draw.rectangle((60, 25, 63, 70), fill=BLACK)

    assert detect_leaf_pattern(image) is None


def test_round_black_spots():
    """Recognize compact circular dark spots."""
    image = create_leaf()
    draw = ImageDraw.Draw(image)

    draw.ellipse((30, 30, 42, 42), fill=BLACK)
    draw.ellipse((50, 50, 65, 65), fill=BLACK)

    assert detect_leaf_pattern(image) == "black_spots"
