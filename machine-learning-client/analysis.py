"""Identify dominant leaf colors using K-Means clustering."""

import numpy as np
from sklearn.cluster import KMeans

from image_loader import load_image
from leaf_patterns import detect_leaf_patterns


def classify_color(rgb):
    """Map a cluster center to a supported leaf color."""
    red, green, blue = rgb

    if red > 1.15 * green and green > 1.15 * blue:
        return "brown"

    if red >= 0.95 * green and green > 1.35 * blue and red > 110:
        return "yellow"

    if green > 1.15 * red and green > 1.15 * blue:
        return "dark_green" if green < 145 else "pale_green"

    return None


def get_additional_colors(totals, base_color):
    """Identify significant secondary leaf colors."""
    total = sum(totals.values())

    return [
        color
        for color, amount in totals.items()
        if color != base_color
        and (
            (color == "yellow" and amount / total >= 0.15)
            or (color == "brown" and amount / total >= 0.30)
        )
    ]


def analyze_image(image_data):
    """Return dominant color and percentages of recognized pixels."""
    image = load_image(image_data)
    values = np.asarray(image, dtype=float).reshape(-1, 3)

    # Exclude neutral and very dark pixels, often background or shadows.
    mask = (values.max(axis=1) - values.min(axis=1) >= 25) & (values.max(axis=1) >= 45)
    pixels = values[mask]

    if len(pixels) == 0:
        raise ValueError("No recognizable leaf colors")

    # Avoid requesting more clusters than distinct colors in the photo.
    count = min(5, len(np.unique(pixels, axis=0)))
    model = KMeans(n_clusters=count, random_state=42, n_init=10)
    labels = model.fit_predict(pixels)

    totals = {}

    for index, center in enumerate(model.cluster_centers_):
        color = classify_color(center)

        if color:
            totals[color] = totals.get(color, 0) + int(np.sum(labels == index))

    if not totals:
        raise ValueError("No recognizable leaf colors")

    total = sum(totals.values())
    base_color = max(totals, key=totals.get)
    patterns = detect_leaf_patterns(image)

    return {
        "dominant_color": patterns[0] if patterns else base_color,
        "base_color": base_color,
        "patterns": patterns,
        "additional_colors": get_additional_colors(totals, base_color),
        "color_percentages": {
            color: round(amount / total * 100, 2) for color, amount in totals.items()
        },
        "recognized_fraction": round(total / len(values), 4),
    }
