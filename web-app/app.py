"""Flask web application for capturing and managing photos."""

import os

from bson import ObjectId
from bson.errors import InvalidId
from flask import (
    Flask,
    Response,
    render_template,
    request,
    send_from_directory,
    redirect,
    url_for,
)
from flask_login import LoginManager

from photos import get_photo, save_photo, delete_photo
from register import register_bp
from database import users_collection
from login import LoginUser, login_bp

app = Flask(__name__, template_folder=".")
app.secret_key = os.environ["SECRET_KEY"]
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
app.register_blueprint(register_bp)
app.register_blueprint(login_bp)

PAGE_ASSETS = (
    "garden.css",
    "scanner.css",
    "scanner.js",
    "login.css",
    "register.css",
    "waiting.css",
    "waiting.js",
    "care-guide.css",
    "care-guide.js",
)
PAGE_ASSET_CHOICES = ",".join(map(repr, PAGE_ASSETS))


@login_manager.user_loader
def load_user(user_id):
    """Load a user from MongoDB using their ID."""
    try:
        user = users_collection.find_one({"_id": ObjectId(user_id)})
    except (InvalidId, TypeError):
        return None

    return LoginUser(user) if user else None


@app.get("/")
def home():
    """Redirect visitors to the login page."""
    return redirect(url_for("login"))


@app.get("/scanner.html")
@app.get("/scanner")
def scanner():
    """Render the scanner page."""
    return render_template("scanner.html")


@app.get("/login")
def login():
    """Render the login page."""
    return render_template("login.html")


@app.get("/register")
def register():
    """Render the registration page."""
    return render_template("register.html")


@app.get("/logo/plant.png", defaults={"filename": "logo/plant.png"})
@app.get(f"/<any({PAGE_ASSET_CHOICES}):filename>")
def page_asset(filename):
    """Serve the allowed page assets."""
    return send_from_directory(app.template_folder, filename)


@app.get("/garden.html")
@app.get("/garden")
def garden():
    """Render the garden page."""
    return render_template("garden.html", image_id=request.args.get("image_id", ""))


@app.get("/waiting.html")
def waiting():
    """Render the analysis waiting page."""
    return render_template("waiting.html")


@app.get("/care-guide.html")
def care_guide():
    """Render the plant care guide."""
    return render_template("care-guide.html")


@app.route("/upload", methods=["POST"])
def upload():
    """Upload and save a photo to the database."""
    image = request.files.get("photo")
    if image is None:
        return {"error": "No photo uploaded"}, 400
    image_id = save_photo(image)
    if image_id is None:
        return {"error": "Empty image"}, 400
    return {"message": "Photo saved!", "image_id": image_id}, 201


@app.route("/photo/<image_id>", methods=["GET"])
def retrieve(image_id):
    """Retrieve a photo using its ID."""
    image = get_photo(image_id)
    if image is None:
        return {"error": "Photo not found"}, 404
    return Response(image["image"], mimetype=image["file_type"])


@app.route("/photo/<image_id>", methods=["DELETE"])
def remove(image_id):
    """Delete a photo using its ID."""
    deleted = delete_photo(image_id)
    if not deleted:
        return {"error": "Photo not found"}, 404
    return {
        "message": "Photo deleted successfully",
    }, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
