"""Test the MongoDB plant analysis worker."""

from io import BytesIO
from unittest.mock import MagicMock, patch

from bson import ObjectId
from PIL import Image
from pymongo.errors import PyMongoError
import pytest

from worker import main, process_next, run_worker

IMAGE_ID = ObjectId("507f1f77bcf86cd799439011")
RESULT_ID = ObjectId("507f1f77bcf86cd799439012")


@pytest.fixture(name="database")
def database_fixture():
    """Create mocked photo and result collections."""
    results = MagicMock()
    photos = MagicMock()

    results.find_one.return_value = {
        "_id": RESULT_ID,
        "image_id": IMAGE_ID,
        "status": "pending",
    }

    return {
        "results": results,
        "photos": photos,
    }


def create_photo():
    """Create a valid green plant image."""
    image = Image.new("RGB", (20, 20), (40, 100, 35))
    buffer = BytesIO()
    image.save(buffer, format="PNG")

    return {
        "_id": IMAGE_ID,
        "image": buffer.getvalue(),
    }


def test_no_pending_job(database):
    """Return False when there are no pending jobs."""
    database["results"].find_one.return_value = None

    assert process_next(database) is False

    database["photos"].find_one.assert_not_called()
    database["results"].update_one.assert_not_called()


def test_successful_analysis(database):
    """Analyze a valid photo and store its leaf color."""
    database["photos"].find_one.return_value = create_photo()

    assert process_next(database) is True

    database["results"].find_one.assert_called_once_with(
        {"status": "pending"},
        sort=[("created_at", 1)],
    )

    database["photos"].find_one.assert_called_once_with({"_id": IMAGE_ID})

    query, update = database["results"].update_one.call_args.args

    assert query == {
        "_id": RESULT_ID,
        "status": "pending",
    }

    assert update["$set"]["status"] == "done"
    assert update["$set"]["leaf_color"] == "dark_green"
    assert "updated_at" in update["$set"]


def test_missing_photo(database):
    """Mark an analysis as failed when its photo is missing."""
    database["photos"].find_one.return_value = None

    assert process_next(database) is True

    update = database["results"].update_one.call_args.args[1]["$set"]

    assert update["status"] == "failed"
    assert update["leaf_color"] is None
    assert update["error"] == "Photo not found"


def test_invalid_photo(database):
    """Mark an invalid image as failed."""
    database["photos"].find_one.return_value = {"image": b"invalid image"}

    assert process_next(database) is True

    update = database["results"].update_one.call_args.args[1]["$set"]

    assert update["status"] == "failed"
    assert update["leaf_color"] is None
    assert "error" in update


def test_missing_image_field(database):
    """Handle a photo document without image data."""
    database["photos"].find_one.return_value = {}

    assert process_next(database) is True

    update = database["results"].update_one.call_args.args[1]["$set"]

    assert update["status"] == "failed"
    assert update["leaf_color"] is None


def test_worker_waits_when_idle(database):
    """Pause the worker when no analysis jobs are available."""
    with patch("worker.process_next", return_value=False):
        with patch("worker.time.sleep", side_effect=KeyboardInterrupt) as sleep:
            with pytest.raises(KeyboardInterrupt):
                run_worker(database)

    sleep.assert_called_once_with(2)


def test_worker_processes_multiple_jobs(database):
    """Continue processing jobs until no pending work remains."""
    with patch(
        "worker.process_next",
        side_effect=[True, True, False],
    ) as process:
        with patch("worker.time.sleep", side_effect=KeyboardInterrupt):
            with pytest.raises(KeyboardInterrupt):
                run_worker(database)

    assert process.call_count == 3


def test_worker_handles_database_error(database):
    """Wait and retry after a temporary database failure."""
    with patch("worker.process_next", side_effect=PyMongoError):
        with patch("worker.time.sleep", side_effect=KeyboardInterrupt) as sleep:
            with pytest.raises(KeyboardInterrupt):
                run_worker(database)

    sleep.assert_called_once_with(2)


def test_missing_mongo_uri(monkeypatch):
    """Require a MongoDB connection URI."""
    monkeypatch.delenv("MONGO_URI", raising=False)

    with pytest.raises(RuntimeError, match="MONGO_URI is missing"):
        main()


def test_main(monkeypatch):
    """Connect to MongoDB using the configured environment."""
    monkeypatch.setenv("MONGO_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MONGO_DB", "test-database")

    with patch("worker.MongoClient") as client:
        with patch("worker.run_worker") as worker:
            main()

    client.assert_called_once_with(
        "mongodb://localhost:27017",
        serverSelectionTimeoutMS=5000,
    )

    connection = client.return_value.__enter__.return_value

    worker.assert_called_once_with(connection["test-database"])
