"""Test the login, garden, scanner, and photo routes."""

from io import BytesIO
from types import SimpleNamespace

import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash

PHOTO_ID = ObjectId("507f1f77bcf86cd799439011")
PHOTO = b"plant image bytes"


def test_account_to_scanner(client, store):
    """Register, sign in, and open the scanner from the garden form."""
    accounts = store["users"]
    accounts.find_one.return_value = None
    assert client.get("/").location == "/login"
    assert client.get("/register").status_code == 200
    data = {"username": "fern", "email": "fern@example.test", "password": "test-only"}
    registered = client.post("/api/register", data=data)
    assert registered.location == "/login"
    saved = accounts.insert_one.call_args.args[0]
    assert check_password_hash(saved["password_hash"], data["password"])
    accounts.find_one.return_value = {**saved, "_id": PHOTO_ID}

    logged_in = client.post("/login", data=data, follow_redirects=True)
    assert logged_in.request.path == "/garden"
    assert b"Create Your Plant Profile" in logged_in.data
    assert b'action="scanner.html"' in logged_in.data
    scanner = client.get("/scanner.html", query_string={"plant_name": "Fern"})
    assert b"Plant Photo Scanner" in scanner.data
    assert client.get("/scanner.js").status_code == 200
    assert client.get("/logout").location == "/login"


@pytest.mark.parametrize(
    ("values", "duplicate", "message"),
    [
        ({}, False, b"Please fill in all fields"),
        ({"password": "short"}, False, b"Password minimum is 8 characters"),
        ({"password": "test-only"}, True, b"already registered"),
    ],
)
def test_registration_rejects_invalid_input(client, store, values, duplicate, message):
    """Show the validation message and avoid inserting an invalid account."""
    accounts = store["users"]
    accounts.find_one.return_value = {"username": "fern"} if duplicate else None
    data = {"username": "fern", "email": "fern@example.test", **values}
    response = client.post("/api/register", data=data, follow_redirects=True)
    assert message in response.data
    accounts.insert_one.assert_not_called()


def test_registration_handles_duplicate_insert(client, store):
    """Handle a duplicate account added after the initial lookup."""
    accounts = store["users"]
    accounts.find_one.return_value = None
    accounts.insert_one.side_effect = DuplicateKeyError("duplicate")
    data = {"username": "fern", "email": "fern@example.test", "password": "test-only"}
    response = client.post("/api/register", data=data, follow_redirects=True)
    assert b"already registered" in response.data


def test_login_rejects_unknown_user(client, store):
    """Show a login error when no username matches."""
    store["users"].find_one.return_value = None
    response = client.post("/login", data={"username": "unknown", "password": "wrong"})
    assert response.status_code == 200
    assert b"Wrong username or password" in response.data


def test_upload_retrieve_and_delete_photo(client, store):
    """Keep the saved photo ID and MIME type consistent across the API."""
    photos = store["photos"]
    photos.insert_one.return_value = SimpleNamespace(inserted_id=PHOTO_ID)
    response = client.post("/upload", data={"photo": (BytesIO(PHOTO), "plant.jpg")})
    assert response.status_code == 201
    assert response.json["image_id"] == str(PHOTO_ID)
    saved = photos.insert_one.call_args.args[0]
    assert bytes(saved["image"]) == PHOTO

    photos.find_one.return_value = saved
    retrieved = client.get(f"/photo/{PHOTO_ID}")
    assert retrieved.status_code == 200
    assert retrieved.mimetype == "image/jpeg"
    assert retrieved.data == PHOTO

    photos.delete_one.return_value = SimpleNamespace(deleted_count=1)
    assert client.delete(f"/photo/{PHOTO_ID}").status_code == 200
    photos.delete_one.assert_called_once_with({"_id": PHOTO_ID})


def test_upload_rejects_missing_or_empty_photo(client, store):
    """Reject both missing parts and empty file contents."""
    assert client.post("/upload").status_code == 400
    empty = client.post("/upload", data={"photo": (BytesIO(), "plant.jpg")})
    assert empty.status_code == 400
    assert empty.json["error"] == "Empty image"
    store["photos"].insert_one.assert_not_called()


def test_missing_and_invalid_photos_return_404(client, store):
    """Return 404 whether the ID is invalid or the document does not exist."""
    photos = store["photos"]
    photos.find_one.return_value = None
    photos.delete_one.return_value = SimpleNamespace(deleted_count=0)
    for image_id in ("invalid", PHOTO_ID):
        assert client.get(f"/photo/{image_id}").status_code == 404
        assert client.delete(f"/photo/{image_id}").status_code == 404
    photos.find_one.assert_called_once_with({"_id": PHOTO_ID})
    photos.delete_one.assert_called_once_with({"_id": PHOTO_ID})
