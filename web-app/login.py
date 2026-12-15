"""Handle user account login."""

from flask import Blueprint, redirect, render_template, request, url_for
from flask_login import UserMixin, login_user, logout_user
from werkzeug.security import check_password_hash
from database import users_collection


class LoginUser(UserMixin):
    """Represent a logged-in application user."""

    def __init__(self, doc):
        """Initialize a user from a database document."""
        self.id = str(doc["_id"])

    def get_id(self):
        """Return the user's ID."""
        return self.id


login_bp = Blueprint("login", __name__)


@login_bp.post("/")
@login_bp.post("/login")
@login_bp.post("/login.html")
def login_submit():
    """Authenticate a user using their username or email."""

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    found = users_collection.find_one(
        {
            "$or": [
                {"username": username},
                {"username": username.lower()},
                {"email": username.lower()},
            ]
        }
    )

    if (
        found
        and found.get("password_hash")
        and check_password_hash(found["password_hash"], password)
    ):
        login_user(LoginUser(found))
        return redirect(url_for("webcam"))

    return render_template("login.html", error="Wrong username or password.")


@login_bp.get("/logout")
def logout():
    """Log out the current user and redirect to the login page."""
    logout_user()
    return redirect(url_for("login"))
