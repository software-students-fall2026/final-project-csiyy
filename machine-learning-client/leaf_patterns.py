"""Detect spatial discoloration patterns in plant photos."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def create_color_masks(values):
    """Identify green, brown, and nearly black pixels."""
    red = values[:, :, 0]
    green = values[:, :, 1]
    blue = values[:, :, 2]

    green_mask = (green >= 0.9 * red) & (green > 1.15 * blue) & (green >= 45)

    brown_mask = (
        (red > 1.15 * green) & (green > 1.15 * blue) & (red >= 45) & (red - blue >= 25)
    )

    brightness = values.max(axis=2)
    color_difference = brightness - values.min(axis=2)

    black_mask = (
        (brightness < 110)
        & (color_difference <= 25)
        & (green <= 1.18 * np.maximum(red, blue))
    )

    return green_mask, brown_mask, black_mask


def find_enclosed_regions(mask):
    """Find holes inside recognized leaf tissue."""
    padded = np.pad(mask, 1, constant_values=False)
    image = Image.fromarray(padded.astype(np.uint8) * 255)

    # Mark background pixels connected to the outside of the image.
    ImageDraw.floodfill(image, (0, 0), 128, thresh=0)

    return np.asarray(image)[1:-1, 1:-1] == 0


def collect_region(remaining):
    """Collect connected pixels belonging to the same dark region."""
    start = remaining.pop()
    stack = [start]
    region = {start}

    while stack:
        y, x = stack.pop()

        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            neighbor = (y + dy, x + dx)

            if neighbor in remaining:
                remaining.remove(neighbor)
                region.add(neighbor)
                stack.append(neighbor)

    return region


def get_region_boundary(region, shape):
    """Find the surrounding pixels of a connected region."""
    height, width = shape
    boundary = set()

    for y, x in region:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ny, nx = y + dy, x + dx

                if 0 <= ny < height and 0 <= nx < width:
                    if (ny, nx) not in region:
                        boundary.add((ny, nx))

    return boundary


def is_compact_spot(region):
    """Check whether a dark region resembles a compact spot."""
    rows = [y for y, x in region]
    columns = [x for y, x in region]

    height = max(rows) - min(rows) + 1
    width = max(columns) - min(columns) + 1

    area = len(region)

    aspect_ratio = min(width, height) / max(width, height)
    fill_ratio = area / (width * height)

    perimeter = 0

    for y, x in region:
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if (y + dy, x + dx) not in region:
                perimeter += 1

    circularity = 4 * np.pi * area / perimeter**2

    return aspect_ratio >= 0.4 and fill_ratio >= 0.4 and circularity >= 0.3


def count_valid_spots(spots, leaf_tissue_mask, leaf_area):
    """Count dark regions sufficiently surrounded by leaf tissue."""
    remaining = set(zip(*np.where(spots)))
    valid_area = 0
    minimum_area = max(4, leaf_area * 0.0002)

    while remaining:
        region = collect_region(remaining)

        if len(region) < minimum_area:
            continue

        if not is_compact_spot(region):
            continue

        boundary = get_region_boundary(region, spots.shape)

        for _ in range(2):
            boundary = boundary | get_region_boundary(region | boundary, spots.shape)

        if boundary:
            tissue_neighbors = sum(leaf_tissue_mask[y, x] for y, x in boundary)
            if tissue_neighbors / len(boundary) >= 0.60:
                valid_area += len(region)

    return valid_area


def detect_black_spots(green_mask, brown_mask, black_mask):
    """Detect dark regions surrounded by leaf tissue."""
    leaf_tissue = (green_mask | brown_mask) & ~black_mask
    leaf_area = np.count_nonzero(leaf_tissue | black_mask)

    if leaf_area == 0:
        return False

    valid_area = count_valid_spots(black_mask, green_mask & ~black_mask, leaf_area)
    spot_ratio = valid_area / leaf_area
    green_ratio = np.count_nonzero(green_mask & ~black_mask) / leaf_area

    return 0.01 <= spot_ratio <= 0.4 and green_ratio >= 0.15


def detect_brown_tips(green_mask, brown_mask):
    """Detect brown discoloration along estimated leaf boundaries."""
    leaf_mask = green_mask | brown_mask
    leaf_area = np.count_nonzero(leaf_mask)
    brown_area = np.count_nonzero(brown_mask)

    if leaf_area == 0 or brown_area == 0:
        return False

    brown_ratio = brown_area / leaf_area

    if not 0.05 <= brown_ratio <= 0.65:
        return False

    # Estimate the leaf boundary by shrinking its mask.
    padded = np.pad(leaf_mask, 1, constant_values=False)
    leaf_image = Image.fromarray(padded.astype(np.uint8) * 255)

    interior = np.asarray(leaf_image.filter(ImageFilter.MinFilter(3)))
    interior = interior[1:-1, 1:-1] > 0

    boundary = leaf_mask & ~interior
    brown_boundary = boundary & brown_mask

    # Measure contact between brown regions and green tissue.
    green_image = Image.fromarray(green_mask.astype(np.uint8) * 255)
    nearby_green = np.asarray(green_image.filter(ImageFilter.MaxFilter(3))) > 0

    contact_ratio = np.count_nonzero(brown_mask & nearby_green) / brown_area

    boundary_ratio = np.count_nonzero(brown_boundary) / brown_area

    return bool(contact_ratio >= 0.08 and boundary_ratio >= 0.12)


def detect_leaf_patterns(image):
    """Return a discoloration pattern when sufficient evidence exists."""
    values = np.asarray(image, dtype=float)

    green_mask, brown_mask, black_mask = create_color_masks(values)

    patterns = []

    if detect_black_spots(green_mask, brown_mask, black_mask):
        patterns.append("black_spots")

    if detect_brown_tips(green_mask, brown_mask):
        patterns.append("brown_tips")

    return patterns


def detect_leaf_pattern(image):
    """Return the primary discoloration pattern."""
    patterns = detect_leaf_patterns(image)
    return patterns[0] if patterns else None
