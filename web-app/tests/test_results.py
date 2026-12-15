"""Test the results database and care guide routes."""

from importlib import import_module
from types import SimpleNamespace

import pytest
from bson import ObjectId

PHOTO_ID = ObjectId("507f1f77bcf86cd799439011")


@pytest.fixture(name="results_module")
def results_module_fixture(request):
    """Load the results module."""
    request.getfixturevalue("app")
    return import_module("results")


def test_create_result(results_module, store):
    """Create a pending result for a photo."""
    results = store["results"]

    assert results_module.create_result(str(PHOTO_ID))

    query, update = results.update_one.call_args.args
    assert query == {"image_id": PHOTO_ID}
    assert update["$setOnInsert"]["status"] == "pending"
    assert update["$setOnInsert"]["leaf_color"] is None
    assert "created_at" in update["$setOnInsert"]
    assert results.update_one.call_args.kwargs["upsert"] is True


def test_get_result(results_module, store):
    """Get a saved result."""
    saved = {
        "image_id": PHOTO_ID,
        "status": "done",
        "leaf_color": "yellow",
    }
    store["results"].find_one.return_value = saved

    assert results_module.get_result(str(PHOTO_ID)) == saved
    store["results"].find_one.assert_called_once_with({"image_id": PHOTO_ID})


def test_missing_result(results_module, store):
    """Check for a result that does not exist."""
    store["results"].find_one.return_value = None
    assert results_module.get_result(str(PHOTO_ID)) is None


@pytest.mark.parametrize(
    "color",
    ["dark_green", "pale_green", "yellow", "brown", "brown_tips", "black_spots"],
)
def test_complete_result(results_module, store, color):
    """Save the leaf color after analysis."""
    results = store["results"]
    results.update_one.return_value = SimpleNamespace(matched_count=1)

    assert results_module.complete_result(str(PHOTO_ID), color)

    query, update = results.update_one.call_args.args
    assert query == {"image_id": PHOTO_ID, "status": "pending"}
    assert update["$set"]["status"] == "done"
    assert update["$set"]["leaf_color"] == color


def test_invalid_leaf_color(results_module, store):
    """Do not save an unsupported leaf color."""
    assert not results_module.complete_result(str(PHOTO_ID), "purple")
    store["results"].update_one.assert_not_called()


def test_fail_result(results_module, store):
    """Update the result when analysis fails."""
    results = store["results"]
    results.update_one.return_value = SimpleNamespace(matched_count=1)

    assert results_module.fail_result(str(PHOTO_ID), "Analysis failed")

    query, update = results.update_one.call_args.args
    assert query == {"image_id": PHOTO_ID, "status": "pending"}
    assert update["$set"]["status"] == "failed"
    assert update["$set"]["error"] == "Analysis failed"


def test_update_missing_result(results_module, store):
    """Do not update a result that does not exist."""
    store["results"].update_one.return_value = SimpleNamespace(matched_count=0)

    assert not results_module.complete_result(str(PHOTO_ID), "yellow")
    assert not results_module.fail_result(str(PHOTO_ID), "Analysis failed")


def test_delete_result(results_module, store):
    """Delete a saved analysis result."""
    results = store["results"]
    results.delete_one.return_value = SimpleNamespace(deleted_count=1)

    assert results_module.delete_result(str(PHOTO_ID))
    results.delete_one.assert_called_once_with({"image_id": PHOTO_ID})


def test_delete_missing_result(results_module, store):
    """Try deleting a result that does not exist."""
    store["results"].delete_one.return_value = SimpleNamespace(deleted_count=0)

    assert not results_module.delete_result(str(PHOTO_ID))


def test_invalid_image_id(results_module, store):
    """Reject invalid IDs for database operations."""
    results = store["results"]

    assert not results_module.create_result("invalid")
    assert results_module.get_result("invalid") is None
    assert not results_module.complete_result("invalid", "yellow")
    assert not results_module.fail_result("invalid", "Analysis failed")
    assert not results_module.delete_result("invalid")

    results.update_one.assert_not_called()
    results.find_one.assert_not_called()
    results.delete_one.assert_not_called()


@pytest.mark.parametrize(
    ("status", "color"),
    [
        ("pending", None),
        ("done", "yellow"),
        ("failed", None),
    ],
)
def test_results_route(signed_in_client, store, owner_id, status, color):
    """Check the response for each analysis status."""
    store["photos"].find_one.return_value = {"_id": PHOTO_ID}
    store["results"].find_one.return_value = {
        "image_id": PHOTO_ID,
        "status": status,
        "leaf_color": color,
    }

    response = signed_in_client.get(f"/results/{PHOTO_ID}")

    assert response.status_code == 200
    assert response.json["image_id"] == str(PHOTO_ID)
    assert response.json["status"] == status
    assert response.json["leaf_color"] == color
    assert response.headers["Cache-Control"] == "no-store"
    store["photos"].find_one.assert_called_once_with(
        {"_id": PHOTO_ID, "owner_id": owner_id}, {"_id": 1}
    )


def test_missing_results_route(signed_in_client, store):
    """Return 404 for missing or invalid results."""
    store["photos"].find_one.return_value = {"_id": PHOTO_ID}
    store["results"].find_one.return_value = None

    assert signed_in_client.get(f"/results/{PHOTO_ID}").status_code == 404
    assert signed_in_client.get("/results/invalid").status_code == 404


def test_leaf_color_details(client, store):
    """Get care tips for a yellow leaf."""
    colors = store["leaf_colors"]
    saved = {
        "color": "yellow",
        "label": "Yellow",
        "status": "warning",
        "meaning": "The plant may need attention.",
        "tips": ["Check watering frequency"],
    }
    colors.find_one.return_value = saved

    response = client.get("/leaf-colors/yellow")

    assert response.status_code == 200
    assert response.json == saved
    colors.find_one.assert_called_once_with({"color": "yellow"}, {"_id": 0})


def test_missing_leaf_color(client, store):
    """Return 404 for an unknown leaf color."""
    store["leaf_colors"].find_one.return_value = None

    response = client.get("/leaf-colors/unknown")

    assert response.status_code == 404


def test_leaf_color_uppercase(client, store):
    """Accept uppercase leaf colors."""
    colors = store["leaf_colors"]
    colors.find_one.return_value = {"color": "yellow"}

    assert client.get("/leaf-colors/YELLOW").status_code == 200
    colors.find_one.assert_called_once_with({"color": "yellow"}, {"_id": 0})
