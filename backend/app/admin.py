"""The admin account: lists the users, deletes and revives them.

Deleting is reversible. The user moves to the "graveyard" (User.deleted_at): they are
logged out and can't log in, but their expenses, name and email are kept.
"""
import click
from flask import Blueprint, jsonify
from flask.cli import with_appcontext
from flask_login import current_user

from .errors import ApiError, not_found_error
from .extensions import db
from .models import User, now
from .validation import ADMIN_USERNAME

bp = Blueprint("admin", __name__, url_prefix="/api/admin")

# The admin logs in by name and gets no email; this can't clash with a real address.
ADMIN_EMAIL = "admin@localhost"
MIN_ADMIN_PASSWORD_LENGTH = 12


@bp.before_request
def require_admin():
    # Being logged in at all is checked in create_app.
    if not current_user.is_admin:
        raise ApiError("Only the administrator can do this.", 403, "forbidden")


def _iso(value):
    """Stored times are UTC without saying so; add it for the browser."""
    return value and value.isoformat(timespec="seconds") + "Z"


def _user_info(user):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "first_login_at": _iso(user.created_at),
        "last_login_at": _iso(user.last_login_at),
        "deleted_at": _iso(user.deleted_at),
    }


def _get_user(user_id):
    user = db.session.scalar(db.select(User).filter_by(id=user_id, is_admin=False))
    if user is None:
        raise not_found_error("user")
    return user


@bp.get("/users")
def list_users():
    query = db.select(User).filter_by(is_admin=False).order_by(User.username_key)
    return jsonify(users=[_user_info(user) for user in db.session.scalars(query)])


@bp.delete("/users/<int:user_id>")
def delete_user(user_id):
    user = _get_user(user_id)
    if not user.deleted_at:
        user.deleted_at = now()
        user.sign_out_everywhere()
        db.session.commit()
    return jsonify(ok=True)


@bp.post("/users/<int:user_id>/revive")
def revive_user(user_id):
    _get_user(user_id).deleted_at = None
    db.session.commit()
    return jsonify(ok=True)


@click.command("create-admin")
@click.password_option(help="Asked for if left out.")
@with_appcontext
def create_admin(password):
    """Create the "admin" account, or give it a new password."""
    if len(password) < MIN_ADMIN_PASSWORD_LENGTH:
        raise click.ClickException(
            f"Use at least {MIN_ADMIN_PASSWORD_LENGTH} characters for the admin."
        )
    user = db.session.scalar(db.select(User).filter_by(username_key=ADMIN_USERNAME))
    if user and not user.is_admin:
        # Registered before the name was reserved. It may be a stranger's account.
        raise click.ClickException(
            'A normal user is already called "admin". Change that username in its '
            "account settings first, then run this again."
        )
    created = user is None
    if created:
        user = User(email=ADMIN_EMAIL, is_admin=True)
        user.set_username(ADMIN_USERNAME)
        db.session.add(user)
    user.set_password(password)
    db.session.commit()
    click.echo("Admin account created." if created else "Admin password changed.")
