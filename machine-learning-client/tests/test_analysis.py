"""Test K-Means leaf color analysis with synthetic photos."""

from io import BytesIO

from PIL import Image
import pytest

from analysis import analyze_image, classify_color


def encode(image):
    """Encode a test image as PNG bytes."""
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("rgb", "expected"),
    [
        ((40, 100, 35), "dark_green"),
        ((120, 190, 75), "pale_green"),
        ((220, 200, 40), "yellow"),
        ((135, 80, 35), "brown"),
    ],
)
def test_solid_color(rgb, expected):
    """Classify a photo containing one supported color."""
    result = analyze_image(encode(Image.new("RGB", (20, 20), rgb)))

    assert result["dominant_color"] == expected
    assert result["color_percentages"] == {expected: 100.0}
    assert result["recognized_fraction"] == 1.0


def test_mixed_colors():
    """Combine clusters of the same class and ignore white background."""
    image = Image.new("RGB", (100, 10), "white")

    image.paste((40, 100, 35), (0, 0, 30, 10))
    image.paste((50, 120, 40), (30, 0, 60, 10))
    image.paste((220, 200, 40), (60, 0, 80, 10))

    result = analyze_image(encode(image))

    assert result["dominant_color"] == "dark_green"
    assert result["color_percentages"] == {
        "dark_green": 75.0,
        "yellow": 25.0,
    }
    assert result["recognized_fraction"] == 0.8


@pytest.mark.parametrize(
    "rgb",
    [(255, 255, 255), (0, 0, 0), (10, 30, 220)],
)
def test_no_leaf_colors(rgb):
    """Reject neutral backgrounds and unsupported colors."""
    with pytest.raises(ValueError, match="No recognizable leaf colors"):
        analyze_image(encode(Image.new("RGB", (20, 20), rgb)))


def test_invalid_image():
    """Propagate invalid image errors from the shared loader."""
    with pytest.raises(ValueError, match="Invalid image data"):
        analyze_image(b"not an image")


def test_unrecognized_color():
    """Do not assign a leaf category to blue."""
    assert classify_color((10, 30, 220)) is None
