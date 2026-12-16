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
from flask_login import LoginManager, current_user, login_required
from werkzeug.exceptions import BadRequest

from photos import MAX_PHOTO_BYTES, get_photo, save_photo, delete_photo
from register import register_bp
from database import users_collection
from login import LoginUser, login_bp
from results import create_result, get_result, delete_result
from leaf_colors import get_leaf_color

app = Flask(__name__, template_folder=".")
app.secret_key = os.environ["SECRET_KEY"]
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
app.register_blueprint(register_bp)
app.register_blueprint(login_bp)

PAGE_ASSETS = (
    "'garden.css','scanner.css','scanner.js',"
    "'login.css','register.css',"
    "'waiting.css','waiting.js',"
    "'care-guide.css','care-guide.js'"
)


@login_manager.user_loader
def load_user(user_id):
    """Load a user from MongoDB using their ID."""
    try:
        user = users_collection.find_one({"_id": ObjectId(user_id)})
    except (InvalidId, TypeError):
        return None

    return LoginUser(user) if user else None


@login_manager.unauthorized_handler
def login_required_response():
    """Return an authentication error for protected API routes."""
    return {"error": "Sign in to access plant photos and results"}, 401


@app.errorhandler(413)
def upload_too_large(_error):
    """Report the upload size limit as a JSON response."""
    return {"error": "Photo uploads must be 10 MB or smaller"}, 413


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


@app.get(f"/<any({PAGE_ASSETS}):filename>")
def page_asset(filename):
    """Serve the CSS and JavaScript for each page."""
    return send_from_directory(app.template_folder, filename)


@app.get("/logo/<path:filename>")
def logo_asset(filename):
    """Serve logo images."""
    return send_from_directory(os.path.join(app.root_path, "logo"), filename)


@app.get("/garden.html")
@app.get("/garden")
def garden():
    """Render the garden page."""
    return render_template("garden.html", image_id=request.args.get("image_id", ""))


@app.get("/results/<image_id>")
@login_required
def analysis_result(image_id):
    """Return the current analysis status for an uploaded photo."""
    owner_id = ObjectId(current_user.get_id())
    if get_photo(image_id, owner_id, {"_id": 1}) is None:
        return {"error": "Result not found"}, 404

    result = get_result(image_id)

    if result is None:
        return {"error": "Result not found"}, 404

    return (
        {
            "image_id": image_id,
            "status": result["status"],
            "leaf_color": result.get("leaf_color"),
            "base_color": result.get("base_color"),
            "patterns": result.get("patterns", []),
            "additional_colors": result.get("additional_colors", []),
        },
        200,
        {"Cache-Control": "no-store"},
    )


@app.get("/leaf-colors/<color>")
def leaf_color_details(color):
    """Return plant care recommendations for a leaf color."""
    entry = get_leaf_color(color)

    if entry is None:
        return {"error": "Leaf color not found"}, 404

    return entry, 200


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    """Upload a photo and create a pending analysis result."""
    request.max_content_length = MAX_PHOTO_BYTES + 1024 * 1024
    image = request.files.get("photo")

    if image is None:
        return {"error": "No photo uploaded"}, 400

    try:
        image_id = save_photo(image, ObjectId(current_user.get_id()))
    except BadRequest as error:
        return {"error": error.description}, 400

    create_result(image_id)

    return {
        "message": "Photo saved!",
        "image_id": image_id,
    }, 201


@app.route("/photo/<image_id>", methods=["GET"])
@login_required
def retrieve(image_id):
    """Retrieve a photo using its ID."""
    image = get_photo(image_id, ObjectId(current_user.get_id()))
    if image is None:
        return {"error": "Photo not found"}, 404
    return Response(
        image["image"],
        mimetype=image["file_type"],
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.route("/photo/<image_id>", methods=["DELETE"])
@login_required
def remove(image_id):
    """Delete a photo and its associated analysis result."""
    deleted = delete_photo(image_id, ObjectId(current_user.get_id()))

    if not deleted:
        return {"error": "Photo not found"}, 404

    delete_result(image_id)

    return {
        "message": "Photo deleted successfully",
    }, 200


@app.get("/waiting.html")
@app.get("/waiting")
def waiting():
    """Render the plant analysis waiting page."""
    return render_template("waiting.html")


@app.get("/care-guide.html")
@app.get("/care-guide")
def care_guide():
    """Render the plant care guide."""
    return render_template("care-guide.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
