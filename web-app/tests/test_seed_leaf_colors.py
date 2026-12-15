"""Tests for the leaf color seed script."""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "seed"))

import seed_leaf_colors as slc  # pylint: disable=wrong-import-position


def make_entry(color="yellow", status="warning", tips=None):
    """Build a valid entry for tests."""
    return {
        "color": color,
        "label": color.title(),
        "status": status,
        "meaning": "test meaning",
        "tips": tips if tips is not None else ["water less"],
    }


def test_real_data_file_is_valid():
    """The shipped leaf_colors.json passes validation."""
    entries = slc.load_leaf_colors()
    slc.validate_all(entries)
    assert len(entries) >= 6


def test_load_from_custom_path(tmp_path):
    """Entries can be loaded from any JSON file path."""
    path = tmp_path / "colors.json"
    path.write_text(json.dumps([make_entry()]), encoding="utf-8")
    assert slc.load_leaf_colors(path)[0]["color"] == "yellow"


def test_missing_field_raises():
    """An entry without a required field is rejected."""
    entry = make_entry()
    del entry["meaning"]
    with pytest.raises(ValueError, match="missing fields"):
        slc.validate_entry(entry)


def test_invalid_status_raises():
    """An entry with an unknown status is rejected."""
    with pytest.raises(ValueError, match="Invalid status"):
        slc.validate_entry(make_entry(status="dying"))


def test_empty_tips_raises():
    """An entry with no tips is rejected."""
    with pytest.raises(ValueError, match="at least one tip"):
        slc.validate_entry(make_entry(tips=[]))


def test_duplicate_color_raises():
    """The same color cannot appear twice."""
    with pytest.raises(ValueError, match="Duplicate color"):
        slc.validate_all([make_entry(), make_entry()])


def test_seed_upserts_each_entry_and_indexes():
    """Seeding upserts every entry by color and adds a unique index."""
    collection = MagicMock()
    entries = [make_entry("yellow"), make_entry("brown", "critical")]
    assert slc.seed(collection, entries) == 2
    assert collection.update_one.call_count == 2
    collection.update_one.assert_any_call(
        {"color": "brown"}, {"$set": entries[1]}, upsert=True
    )
    collection.create_index.assert_called_once_with("color", unique=True)


def test_seed_rejects_bad_data_before_writing():
    """Bad data stops the seed before anything is written."""
    collection = MagicMock()
    with pytest.raises(ValueError):
        slc.seed(collection, [make_entry(status="bad")])
    collection.update_one.assert_not_called()


def test_get_collection_uses_uri_and_db():
    """The collection comes from the given URI and database name."""
    with patch("pymongo.MongoClient") as client_cls:
        slc.get_collection("mongodb://example:27017", "testdb")
    client_cls.assert_called_once_with("mongodb://example:27017")
    client_cls.return_value.__getitem__.assert_called_once_with("testdb")


def test_main_reads_env_and_seeds(monkeypatch, capsys):
    """main() reads the settings from the environment and seeds."""
    monkeypatch.setenv("MONGO_URI", "mongodb://env:27017")
    monkeypatch.setenv("MONGO_DBNAME", "envdb")
    fake_collection = MagicMock()
    with patch.object(slc, "get_collection", return_value=fake_collection) as getter:
        slc.main()
    getter.assert_called_once_with("mongodb://env:27017", "envdb")
    assert "Seeded 6 leaf colors into envdb.leaf_colors" in capsys.readouterr().out
