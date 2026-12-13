import re
from datetime import datetime

from flask import request

from .errors import ApiError, validation_error
from .extensions import db
from .models import User

MIN_PASSWORD_LENGTH = 8
# Only the create-admin command may use this name (compared case-folded).
ADMIN_USERNAME = "admin"
# No "@": a username can then never be mistaken for an email at login.
USERNAME_RE = re.compile(r"[\w.-]{3,30}")
EMAIL_RE = re.compile(r"[^@\s<>,;:\"()\[\]\\]+@[^@\s<>,;:\"()\[\]\\]+\.[^@\s<>,;:\"()\[\]\\.]+")


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Expected a JSON object.")
    return data


def text(data, key, strip=True):
    """Read a string field; anything missing or of another type counts as empty."""
    value = data.get(key)
    if not isinstance(value, str):
        return ""
    return value.strip() if strip else value


def parse_date(value):
    """Turn "YYYY-MM-DD" into (date, None), or return (None, error)."""
    try:
        day = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None, "Enter a valid date."
    # Catches half-typed years such as 0026, which would make the statistics
    # start two thousand years ago.
    if not 2000 <= day.year <= 2100:
        return None, "Enter a date between 2000 and 2100."
    return day, None


def check_username(username, user_id=None):
    """Return an error message, or None if the username can be used."""
    if not username:
        return "Enter a username."
    if not USERNAME_RE.fullmatch(username):
        return "Use 3–30 letters, numbers, dots, dashes or underscores."
    query = db.select(User.id).filter_by(username_key=username.casefold())
    owner_id = db.session.scalar(query)
    if owner_id is not None and owner_id == user_id:
        return None
    if owner_id is not None or username.casefold() == ADMIN_USERNAME:
        return "This username is already taken."


def check_email(email, user_id=None):
    """Return an error message, or None if the (lowercased) email can be used."""
    if not email:
        return "Enter your email."
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        return "Enter a valid email address."
    if db.session.scalar(db.select(User.id).filter_by(email=email)) not in (None, user_id):
        return "This email is already in use."


def check_new_password(password, confirm):
    errors = {}
    if len(password) < MIN_PASSWORD_LENGTH:
        errors["password"] = f"Use at least {MIN_PASSWORD_LENGTH} characters."
    elif password != confirm:
        errors["confirm_password"] = "The passwords don't match."
    return errors


def raise_if_errors(errors):
    errors = {field: message for field, message in errors.items() if message}
    if errors:
        raise validation_error(errors)
