"""Run the real Flask app against isolated MongoDB collections."""

from importlib import import_module
from unittest.mock import MagicMock, Mock

import pytest
from bson import ObjectId
from werkzeug.security import generate_password_hash


@pytest.fixture(scope="session", name="collections")
def collections_fixture():
    """Provide the collections bound when the app loads."""
    return {name: Mock() for name in ("photos", "users", "leaf_colors", "results")}


@pytest.fixture(scope="session", name="app")
def app_fixture(collections):
    """Load the app without making any network calls to MongoDB."""
    mongo = MagicMock()
    mongo.__getitem__.return_value = collections
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("MONGO_URI", "mongodb://localhost:27017")
        patch.setenv("SECRET_KEY", "test-only")
        patch.setattr("pymongo.MongoClient", Mock(return_value=mongo))
        application = import_module("app").app
    application.config["TESTING"] = True
    return application


@pytest.fixture(name="store")
def store_fixture(collections):
    """Clear configured database results between requests in different tests."""
    for collection in collections.values():
        collection.reset_mock(return_value=True, side_effect=True)

    collections["results"].delete_one.return_value = Mock(deleted_count=1)

    return collections


@pytest.fixture(name="owner_id")
def owner_id_fixture():
    """Identify the signed-in test account."""
    return ObjectId("507f1f77bcf86cd799439012")


@pytest.fixture
def signed_in_client(client, store, owner_id):
    """Sign in through Flask before exercising protected endpoints."""
    store["users"].find_one.return_value = {
        "_id": owner_id,
        "username": "fern",
        "password_hash": generate_password_hash("test-only"),
    }
    response = client.post("/login", data={"username": "fern", "password": "test-only"})
    assert response.location == "/garden"
    return client
