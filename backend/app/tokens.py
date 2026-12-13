import hashlib
import hmac

from flask import current_app
from itsdangerous import BadData, URLSafeTimedSerializer

from .extensions import db
from .models import User

RESET_MAX_AGE = 60 * 60  # 1 hour


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")


def _fingerprint(user):
    """Changes with the password or email, which makes a reset token single-use."""
    return hashlib.sha256(f"{user.password_hash}|{user.email}".encode()).hexdigest()


def create_reset_token(user):
    return _serializer().dumps([user.id, _fingerprint(user)])


def user_for_reset_token(token):
    """Return the token's user, or None if it is invalid, expired or already used."""
    try:
        user_id, fingerprint = _serializer().loads(token, max_age=RESET_MAX_AGE)
    except BadData:
        return None
    user = db.session.get(User, user_id)
    if user and not user.deleted_at and hmac.compare_digest(fingerprint, _fingerprint(user)):
        return user
    return None
