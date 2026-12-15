"""Retrieve plant care information based on leaf color."""

from database import leaf_colors_collection


def get_leaf_color(color):
    """Retrieve care information for a particular leaf color."""
    if not isinstance(color, str) or not color.strip():
        return None

    return leaf_colors_collection.find_one(
        {"color": color.strip().lower()},
        {"_id": 0},
    )
