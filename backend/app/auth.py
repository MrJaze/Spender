from flask import Blueprint, current_app, jsonify
from flask_login import current_user, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from .errors import ApiError
from .extensions import db
from .mail import send_password_reset
from .models import User, now
from .tokens import create_reset_token, user_for_reset_token
from .validation import (
    check_email,
    check_new_password,
    check_username,
    json_body,
    raise_if_errors,
    text,
)

# Reachable without being logged in (see PUBLIC_BLUEPRINTS).
bp = Blueprint("auth", __name__, url_prefix="/api/auth")

# Checked when the account doesn't exist, so both failures take equally long.
_DUMMY_HASH = generate_password_hash("no such account")


def _log_in(user):
    user.last_login_at = now()
    db.session.commit()
    login_user(user, remember=True)


@bp.get("/me")
def me():
    user = current_user.to_dict() if current_user.is_authenticated else None
    return jsonify(user=user)


@bp.post("/register")
def register():
    data = json_body()
    username = text(data, "username")
    email = text(data, "email").lower()
    password = text(data, "password", strip=False)
    raise_if_errors(
        {
            "username": check_username(username),
            "email": check_email(email),
            **check_new_password(password, text(data, "confirm_password", strip=False)),
        }
    )

    user = User(email=email)
    user.set_username(username)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:  # someone else registered it in the meantime
        db.session.rollback()
        raise ApiError("This username or email is already in use.", 409, "conflict")
    _log_in(user)
    return jsonify(user=user.to_dict()), 201


@bp.post("/login")
def login():
    data = json_body()
    identifier = text(data, "identifier")
    password = text(data, "password", strip=False)
    raise_if_errors(
        {
            "identifier": None if identifier else "Enter your email or username.",
            "password": None if password else "Enter your password.",
        }
    )

    if "@" in identifier:
        query = db.select(User).filter_by(email=identifier.lower())
    else:
        query = db.select(User).filter_by(username_key=identifier.casefold())
    user = db.session.scalar(query)
    if not check_password_hash(user.password_hash if user else _DUMMY_HASH, password):
        user = None
    if user is None:
        raise ApiError("Wrong login or password.", 401, "invalid_credentials")
    if user.deleted_at:  # only said to someone who knows the password
        raise ApiError("This account was deleted by the administrator.", 403, "deleted")
    _log_in(user)
    return jsonify(user=user.to_dict())


@bp.post("/logout")
def logout():
    logout_user()
    return jsonify(ok=True)


@bp.post("/forgot-password")
def forgot_password():
    email = text(json_body(), "email").lower()
    raise_if_errors({"email": None if email else "Enter your email."})
    # The admin has no real email; `flask create-admin` sets a new password instead.
    query = db.select(User).filter_by(email=email, is_admin=False, deleted_at=None)
    user = db.session.scalar(query)
    if user:
        link = f"{current_app.config['APP_URL']}/?reset_token={create_reset_token(user)}"
        send_password_reset(user, link)
    # Same answer either way: don't reveal which emails have an account.
    return jsonify(ok=True)


@bp.post("/reset-password")
def reset_password():
    data = json_body()
    user = user_for_reset_token(text(data, "token"))
    if user is None:
        raise ApiError(
            "This reset link has expired or was already used.", 400, "invalid_token"
        )
    password = text(data, "password", strip=False)
    raise_if_errors(
        check_new_password(password, text(data, "confirm_password", strip=False))
    )
    user.set_password(password)
    db.session.commit()
    logout_user()
    return jsonify(ok=True)
