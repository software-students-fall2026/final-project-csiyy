"""Exercise the plant scan page flow in Chromium."""

import json
from pathlib import Path
from threading import Thread
from types import SimpleNamespace

import pytest
from bson import ObjectId
from playwright.sync_api import expect
from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server

WEB_APP = Path(__file__).resolve().parents[1]
PHOTO_ID = ObjectId("507f1f77bcf86cd799439011")


@pytest.fixture(name="live_site")
def live_site_fixture(app, store):
    """Serve the real Flask routes with isolated database collections."""
    store["users"].find_one.return_value = {
        "_id": ObjectId("507f1f77bcf86cd799439012"),
        "username": "fern",
        "password_hash": generate_password_hash("test-only"),
    }
    store["photos"].insert_one.return_value = SimpleNamespace(inserted_id=PHOTO_ID)
    store["photos"].find_one.return_value = {"_id": PHOTO_ID}
    server = make_server("127.0.0.1", 0, app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


@pytest.fixture(name="ready_to_upload")
def ready_to_upload_fixture(page, live_site):
    """Sign in, fill out My Garden, and select a photo in the scanner."""
    page.goto(live_site)
    expect(page).to_have_url(f"{live_site}/login")
    page.get_by_placeholder("Username").fill("fern")
    page.get_by_placeholder("Password").fill("test-only")
    page.get_by_role("button", name="Log In").click()
    expect(page.get_by_role("heading", name="My Garden")).to_be_visible()

    page.get_by_label("Plant name").fill("Fern")
    page.get_by_label("Plant species").fill("Boston fern")
    page.get_by_label("Indoors").check()
    page.get_by_label("How often do you water your plant?").select_option("weekly")
    page.get_by_label("How much sunlight does it receive?").select_option("indirect")
    page.get_by_label("How often do you fertilize your plant?").select_option("never")
    page.get_by_role("button", name="Continue to Plant Scanner").click()
    expect(page.get_by_role("heading", name="Plant Photo Scanner")).to_be_visible()
    expect(page.get_by_text("Fern", exact=True)).to_be_visible()
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Choose Photo").click()
    chooser.value.set_files(WEB_APP / "logo" / "plant.png")
    expect(page.get_by_role("img", name="Captured plant photo")).to_be_visible()
    return page


def submit_scan(page, live_site):
    """Submit the selected photo to Flask and verify the upload response."""
    with page.expect_response(f"{live_site}/upload") as upload:
        page.get_by_role("button", name="Use Photo").click()
    assert upload.value.status == 201


def test_successful_scan_shows_care_guide(ready_to_upload, live_site, store):
    """Poll past a pending result and render the matching care tips."""
    page = ready_to_upload
    seed = json.loads(
        (WEB_APP / "seed" / "leaf_colors.json").read_text(encoding="utf-8")
    )
    yellow = next(entry for entry in seed if entry["color"] == "yellow")
    store["results"].find_one.return_value = {"status": "pending"}
    store["leaf_colors"].find_one.return_value = yellow
    results_url = f"{live_site}/results/{PHOTO_ID}"

    with page.expect_response(results_url) as pending:
        submit_scan(page, live_site)
    assert pending.value.json()["status"] == "pending"
    expect(page).to_have_url(f"{live_site}/waiting.html?image_id={PHOTO_ID}")
    expect(page.get_by_role("heading", name="Checking your plant…")).to_be_visible()
    store["results"].find_one.return_value = {"status": "done", "leaf_color": "yellow"}
    expect(page).to_have_url(
        f"{live_site}/care-guide.html?image_id={PHOTO_ID}&color=yellow"
    )
    expect(page.get_by_role("heading", name="Care Guide")).to_be_visible()
    expect(page.get_by_role("heading", name="Yellow")).to_be_visible()
    expect(page.get_by_text("Needs attention")).to_be_visible()
    expect(page.get_by_text(yellow["tips"][0], exact=True)).to_be_visible()
    store["photos"].insert_one.assert_called_once()
    result_query, result_update = store["results"].update_one.call_args.args
    assert result_query == {"image_id": PHOTO_ID}
    assert result_update["$setOnInsert"]["status"] == "pending"


def test_failed_scan_can_return_to_scanner(ready_to_upload, live_site, store):
    """Keep failed scans on Waiting and give the user a way to retry."""
    page = ready_to_upload
    store["results"].find_one.return_value = {"status": "failed"}

    submit_scan(page, live_site)
    expect(page).to_have_url(f"{live_site}/waiting.html?image_id={PHOTO_ID}")
    expect(
        page.get_by_role("heading", name="We couldn't read that leaf")
    ).to_be_visible()
    page.get_by_role("link", name="Try Another Photo").click()
    expect(page).to_have_url(f"{live_site}/scanner.html")
    expect(page.get_by_role("button", name="Choose Photo")).to_be_visible()
