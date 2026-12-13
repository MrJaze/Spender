import re
from datetime import date, datetime

from flask import Blueprint, jsonify, request
from flask_login import current_user

from .errors import ApiError, not_found_error
from .extensions import db
from .models import Expense
from .tags import user_tags
from .validation import json_body, raise_if_errors, text

bp = Blueprint("expenses", __name__, url_prefix="/api/expenses")

MAX_TITLE_LENGTH = 100
MAX_AMOUNT_CENTS = 999_999_999  # 9.999.999,99 €
AMOUNT_RE = re.compile(r"([0-9]{1,12})(?:[.,]([0-9]{1,2}))?")


def parse_amount(value):
    """Turn "12,50", "12.5" or "12" into (cents, None), or return (None, error)."""
    value = "".join(value.replace("€", "").split())
    if not value:
        return None, "Enter an amount."
    match = AMOUNT_RE.fullmatch(value)
    if not match:
        return None, "Enter an amount like 12,50."
    euros, cents = match.groups(default="")
    total = int(euros) * 100 + int(cents.ljust(2, "0"))
    if total == 0:
        return None, "The amount must be more than 0."
    if total > MAX_AMOUNT_CENTS:
        return None, "This amount is too large."
    return total, None


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date(), None
    except ValueError:
        return None, "Enter a valid date."


def _get_expense(expense_id):
    query = db.select(Expense).filter_by(id=expense_id, user_id=current_user.id)
    expense = db.session.scalar(query)
    if expense is None:
        raise not_found_error("expense")
    return expense


def _save(expense):
    """Validate the request body, store it in `expense` and commit."""
    data = json_body()
    title = text(data, "title")
    title_error = None
    if not title:
        title_error = "Enter a title."
    elif len(title) > MAX_TITLE_LENGTH:
        title_error = f"Use at most {MAX_TITLE_LENGTH} characters."
    amount_cents, amount_error = parse_amount(text(data, "amount"))
    day, date_error = date.today(), None
    if "date" in data:
        day, date_error = _parse_date(text(data, "date"))
    tag_ids = data.get("tag_ids", [])
    tags_error = None if isinstance(tag_ids, list) else "Expected a list of tags."
    raise_if_errors(
        {
            "title": title_error,
            "amount": amount_error,
            "date": date_error,
            "tag_ids": tags_error,
        }
    )

    expense.title = title
    expense.amount_cents = amount_cents
    expense.date = day
    # Ids that aren't the user's are skipped: the tag may just have been deleted
    # on another device, which shouldn't block saving the expense.
    expense.tags = [tag for tag in user_tags() if tag.id in tag_ids]
    db.session.add(expense)
    db.session.commit()
    return jsonify(expense=expense.to_dict())


@bp.get("")
def list_expenses():
    """Expenses, newest first.

    ?search=text  keeps titles containing the text, ignoring case
    ?tag=1&tag=2  keeps expenses that have all of these tags
    """
    search = request.args.get("search", "").strip().casefold()
    try:
        wanted_tags = {int(tag_id) for tag_id in request.args.getlist("tag")}
    except ValueError:
        raise ApiError("Tag filters must be tag ids.")

    query = (
        db.select(Expense)
        .filter_by(user_id=current_user.id)
        .order_by(Expense.date.desc(), Expense.id.desc())
    )
    # Filtered here because SQLite only ignores case for ASCII ("Ż" != "ż").
    return jsonify(
        expenses=[
            expense.to_dict()
            for expense in db.session.scalars(query)
            if search in expense.title.casefold()
            and wanted_tags <= {tag.id for tag in expense.tags}
        ]
    )


@bp.post("")
def create_expense():
    return _save(Expense(user_id=current_user.id)), 201


@bp.put("/<int:expense_id>")
def update_expense(expense_id):
    return _save(_get_expense(expense_id))


@bp.delete("/<int:expense_id>")
def delete_expense(expense_id):
    db.session.delete(_get_expense(expense_id))
    db.session.commit()
    return jsonify(ok=True)
