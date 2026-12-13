import re

from flask import Blueprint, jsonify
from flask_login import current_user
from sqlalchemy.exc import IntegrityError

from .errors import not_found_error, validation_error
from .extensions import db
from .models import Tag
from .validation import json_body, raise_if_errors, text

bp = Blueprint("tags", __name__, url_prefix="/api/tags")

MAX_NAME_LENGTH = 30
COLOR_RE = re.compile(r"#[0-9a-f]{6}")
NAME_TAKEN = "You already have a tag with this name."


def user_tags():
    """The current user's tags, sorted by name."""
    query = db.select(Tag).filter_by(user_id=current_user.id).order_by(Tag.name_key)
    return db.session.scalars(query).all()


def _get_tag(tag_id):
    query = db.select(Tag).filter_by(id=tag_id, user_id=current_user.id)
    tag = db.session.scalar(query)
    if tag is None:
        raise not_found_error("tag")
    return tag


def _save(tag):
    """Validate the request body, store it in `tag` and commit."""
    data = json_body()
    name = " ".join(text(data, "name").split())
    color = text(data, "color").lower()

    name_error = None
    if not name:
        name_error = "Enter a name."
    elif len(name) > MAX_NAME_LENGTH:
        name_error = f"Use at most {MAX_NAME_LENGTH} characters."
    elif any(t.name_key == name.casefold() and t is not tag for t in user_tags()):
        name_error = NAME_TAKEN
    color_error = None if COLOR_RE.fullmatch(color) else "Pick a color."
    raise_if_errors({"name": name_error, "color": color_error})

    tag.set_name(name)
    tag.color = color
    db.session.add(tag)
    try:
        db.session.commit()
    except IntegrityError:  # created in another tab in the meantime
        db.session.rollback()
        raise validation_error({"name": NAME_TAKEN})
    return jsonify(tag=tag.to_dict())


@bp.get("")
def list_tags():
    return jsonify(tags=[tag.to_dict() for tag in user_tags()])


@bp.post("")
def create_tag():
    return _save(Tag(user_id=current_user.id)), 201


@bp.put("/<int:tag_id>")
def update_tag(tag_id):
    return _save(_get_tag(tag_id))


@bp.delete("/<int:tag_id>")
def delete_tag(tag_id):
    # The links to expenses go with it (ON DELETE CASCADE); the expenses stay.
    db.session.delete(_get_tag(tag_id))
    db.session.commit()
    return jsonify(ok=True)
