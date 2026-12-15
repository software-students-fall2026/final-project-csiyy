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
    assert b'action="/scanner"' in logged_in.data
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


def test_garden_page(client):
    """Verify that the garden page renders successfully."""
    response = client.get("/garden")

    assert response.status_code == 200
    assert b"My Garden" in response.data
    assert b"Create Your Plant Profile" in response.data


def test_garden_form_fields(client):
    """Verify that all plant profile fields are present."""
    response = client.get("/garden")

    assert response.status_code == 200

    fields = [
        b'name="plant_name"',
        b'name="species"',
        b'name="location"',
        b'name="watering"',
        b'name="sunlight"',
        b'name="fertilizer"',
        b'name="concerns"',
    ]

    for field in fields:
        assert field in response.data


def test_garden_location_options(client):
    """Verify that indoor and outdoor options are available."""
    response = client.get("/garden")

    assert b'value="indoors"' in response.data
    assert b'value="outdoors"' in response.data


def test_garden_concern_options(client):
    """Verify that plant health concern options are available."""
    response = client.get("/garden")

    concerns = [
        b'value="yellow-leaves"',
        b'value="brown-leaves"',
        b'value="wilting"',
        b'value="slow-growth"',
        b'value="none"',
    ]

    for concern in concerns:
        assert concern in response.data


def test_garden_scanner_navigation(client):
    """Verify that the garden form points to the scanner."""
    response = client.get("/garden")

    assert response.status_code == 200
    assert b'action="/scanner"' in response.data
    assert b"Continue to Plant Scanner" in response.data


def test_plant_profile_submission(client):
    """Verify that the scanner accepts plant profile parameters."""
    plant_data = {
        "plant_name": "Fern",
        "species": "Boston Fern",
        "location": "indoors",
        "watering": "weekly",
        "sunlight": "indirect",
        "fertilizer": "monthly",
        "concerns": "yellow-leaves",
    }

    response = client.get("/scanner", query_string=plant_data)

    assert response.status_code == 200
    assert b"Plant Photo Scanner" in response.data


@pytest.mark.parametrize(
    "path",
    [
        "/garden",
        "/garden.html",
        "/scanner",
        "/scanner.html",
        "/waiting",
        "/waiting.html",
        "/care-guide",
        "/care-guide.html",
    ],
)
def test_page_route_aliases(client, path):
    """Verify that both page URL formats work."""
    response = client.get(path)

    assert response.status_code == 200


@pytest.mark.parametrize(
    "filename",
    [
        "garden.css",
        "scanner.css",
        "login.css",
        "register.css",
        "waiting.css",
        "care-guide.css",
    ],
)
def test_stylesheets(client, filename):
    """Verify that Flask serves application stylesheets."""
    response = client.get(f"/{filename}")

    assert response.status_code == 200
    assert response.mimetype == "text/css"
    assert response.data


@pytest.mark.parametrize("filename", ["scanner.js", "waiting.js", "care-guide.js"])
def test_javascript(client, filename):
    """Verify that Flask serves JavaScript files."""
    response = client.get(f"/{filename}")

    assert response.status_code == 200
    assert response.data


def test_unknown_page_returns_404(client):
    """Verify that nonexistent pages return a 404 response."""
    response = client.get("/nonexistent-page")

    assert response.status_code == 404


def test_unknown_asset_returns_404(client):
    """Verify that nonexistent assets return a 404 response."""
    response = client.get("/nonexistent.css")

    assert response.status_code == 404


def test_logo_asset(client):
    """Verify that the application serves the logo."""
    response = client.get("/logo/plant.png")

    assert response.status_code == 200
    assert response.mimetype == "image/png"


def test_missing_logo_returns_404(client):
    """Verify that missing logo images return 404."""
    response = client.get("/logo/nonexistent.png")

    assert response.status_code == 404
