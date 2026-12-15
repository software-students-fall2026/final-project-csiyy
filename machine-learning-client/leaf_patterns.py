"""Detect spatial discoloration patterns in plant photos."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def create_color_masks(values):
    """Identify green, brown, and nearly black pixels."""
    red = values[:, :, 0]
    green = values[:, :, 1]
    blue = values[:, :, 2]

    green_mask = (green > 1.15 * red) & (green > 1.15 * blue) & (green >= 45)

    brown_mask = (
        (red > 1.15 * green) & (green > 1.15 * blue) & (red >= 45) & (red - blue >= 25)
    )

    black_mask = values.max(axis=2) < 45

    return green_mask, brown_mask, black_mask


def find_enclosed_regions(mask):
    """Find holes inside recognized leaf tissue."""
    padded = np.pad(mask, 1, constant_values=False)
    image = Image.fromarray(padded.astype(np.uint8) * 255)

    # Mark background pixels connected to the outside of the image.
    ImageDraw.floodfill(image, (0, 0), 128, thresh=0)

    return np.asarray(image)[1:-1, 1:-1] == 0


def detect_black_spots(green_mask, brown_mask, black_mask):
    """Detect dark regions enclosed by leaf tissue."""
    leaf_mask = green_mask | brown_mask
    enclosed = find_enclosed_regions(leaf_mask)
    spots = enclosed & black_mask

    leaf_area = np.count_nonzero(leaf_mask | spots)

    if leaf_area == 0:
        return False

    spot_ratio = np.count_nonzero(spots) / leaf_area
    green_ratio = np.count_nonzero(green_mask) / leaf_area

    return 0.01 <= spot_ratio <= 0.25 and green_ratio >= 0.45


def detect_brown_tips(green_mask, brown_mask):
    """Detect brown discoloration along estimated leaf boundaries."""
    leaf_mask = green_mask | brown_mask
    leaf_area = np.count_nonzero(leaf_mask)
    brown_area = np.count_nonzero(brown_mask)

    if leaf_area == 0 or brown_area == 0:
        return False

    brown_ratio = brown_area / leaf_area

    if not 0.02 <= brown_ratio <= 0.35:
        return False

    # Estimate the leaf boundary by shrinking its mask.
    padded = np.pad(leaf_mask, 1, constant_values=False)
    leaf_image = Image.fromarray(padded.astype(np.uint8) * 255)

    interior = np.asarray(leaf_image.filter(ImageFilter.MinFilter(3)))
    interior = interior[1:-1, 1:-1] > 0

    boundary = leaf_mask & ~interior
    brown_boundary = boundary & brown_mask

    # Check whether brown pixels are adjacent to green tissue.
    green_image = Image.fromarray(green_mask.astype(np.uint8) * 255)
    nearby_green = np.asarray(green_image.filter(ImageFilter.MaxFilter(3))) > 0

    touches_green = np.any(brown_mask & nearby_green)
    boundary_ratio = np.count_nonzero(brown_boundary) / brown_area

    return bool(touches_green and boundary_ratio >= 0.08)


def detect_leaf_pattern(image):
    """Return a discoloration pattern when sufficient evidence exists."""
    values = np.asarray(image, dtype=float)

    green_mask, brown_mask, black_mask = create_color_masks(values)

    if detect_black_spots(green_mask, brown_mask, black_mask):
        return "black_spots"

    if detect_brown_tips(green_mask, brown_mask):
        return "brown_tips"

    return None
