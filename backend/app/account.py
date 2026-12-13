from flask import Blueprint, jsonify
from flask_login import current_user, login_user
from sqlalchemy.exc import IntegrityError

from .errors import ApiError
from .extensions import db
from .models import ACCENTS, THEMES
from .validation import (
    check_email,
    check_new_password,
    check_username,
    json_body,
    raise_if_errors,
    text,
)

bp = Blueprint("account", __name__, url_prefix="/api/account")


@bp.patch("")
def update_account():
    """Update any of: username, email, theme, accent."""
    data = json_body()
    username = text(data, "username")
    email = text(data, "email").lower()
    if current_user.is_admin and ("username" in data or "email" in data):
        raise ApiError("The admin account's name and email can't be changed.")
    errors = {}
    if "username" in data:
        errors["username"] = check_username(username, current_user.id)
    if "email" in data:
        errors["email"] = check_email(email, current_user.id)
    if "theme" in data and data["theme"] not in THEMES:
        errors["theme"] = "Unknown theme."
    if "accent" in data and data["accent"] not in ACCENTS:
        errors["accent"] = "Unknown accent color."
    raise_if_errors(errors)

    if "username" in data:
        current_user.set_username(username)
    if "email" in data:
        current_user.email = email
    if "theme" in data:
        current_user.theme = data["theme"]
    if "accent" in data:
        current_user.accent = data["accent"]
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ApiError("This username or email is already in use.", 409, "conflict")
    return jsonify(user=current_user.to_dict())


@bp.post("/password")
def change_password():
    data = json_body()
    password = text(data, "password", strip=False)
    errors = check_new_password(password, text(data, "confirm_password", strip=False))
    if not current_user.check_password(text(data, "current_password", strip=False)):
        errors["current_password"] = "This isn't your current password."
    raise_if_errors(errors)

    user = current_user._get_current_object()
    user.set_password(password)
    db.session.commit()
    # Changing the password signs out all devices; keep this one logged in.
    login_user(user, remember=True)
    return jsonify(ok=True)
