"""Sums of the logged-in user's expenses, grouped by period and tag.

An expense with several tags counts in full for each of them, so tag sums can add
up to more than the total. Totals count every expense once.
"""
from collections import Counter
from datetime import date, timedelta

from flask import Blueprint, jsonify, request
from flask_login import current_user

from .errors import ApiError
from .extensions import db
from .models import Expense
from .tags import user_tags
from .validation import parse_date

bp = Blueprint("stats", __name__, url_prefix="/api/stats")

UNTAGGED = None  # key for expenses without tags, next to the tag ids

# For each granularity: the first day of the period that contains a day.
PERIOD_START = {
    "day": lambda day: day,
    "week": lambda day: day - timedelta(days=day.weekday()),  # Monday
    "month": lambda day: day.replace(day=1),
    "year": lambda day: day.replace(month=1, day=1),
}
# Days to add to a period's first day to land somewhere in the next period.
PERIOD_STEP = {"day": 1, "week": 7, "month": 31, "year": 366}


def _next_start(start, granularity):
    return PERIOD_START[granularity](start + timedelta(days=PERIOD_STEP[granularity]))


def _today():
    """The user's date from ?today=, as the server may be in another time zone."""
    value = request.args.get("today")
    if value is None:
        return date.today()
    day, error = parse_date(value)
    if error:
        raise ApiError(error)
    return day


class Sums:
    """Totals of one period, in cents."""

    def __init__(self):
        self.count = 0
        self.total = 0
        self.by_tag = Counter()  # tag id or UNTAGGED -> cents

    def add(self, expense):
        self.count += 1
        self.total += expense.amount_cents
        for key in [tag.id for tag in expense.tags] or [UNTAGGED]:
            self.by_tag[key] += expense.amount_cents


def _user_expenses():
    return db.select(Expense).filter_by(user_id=current_user.id)


@bp.get("/current-month")
def current_month():
    """This calendar month's total and its sum per tag, largest first."""
    start = PERIOD_START["month"](_today())
    sums = Sums()
    query = _user_expenses().where(
        Expense.date >= start, Expense.date < _next_start(start, "month")
    )
    for expense in db.session.scalars(query):
        sums.add(expense)
    # most_common() is stable, so equal sums keep this order: by name, untagged last.
    order = [tag.id for tag in user_tags()] + [UNTAGGED]
    by_tag = Counter({key: sums.by_tag[key] for key in order if key in sums.by_tag})
    return jsonify(
        month=start.isoformat(),
        count=sums.count,
        total_cents=sums.total,
        # tag_id is null for expenses without tags
        buckets=[
            {"tag_id": key, "amount_cents": cents} for key, cents in by_tag.most_common()
        ],
    )


@bp.get("")
def stats():
    """Sums per period, newest first, from the first expense until today.

    ?granularity=day|week|month|year  default: month
    ?tags=1,2,3                       tags to sum up; default: all, empty: none
    """
    granularity = request.args.get("granularity", "month")
    if granularity not in PERIOD_START:
        raise ApiError("Granularity must be day, week, month or year.")
    tag_ids = _selected_tag_ids()
    start_of = PERIOD_START[granularity]
    current = start_of(_today())

    periods = {}
    for expense in db.session.scalars(_user_expenses()):
        start = start_of(expense.date)
        if start <= current:  # later periods haven't begun yet
            periods.setdefault(start, Sums()).add(expense)

    rows = []
    start = min(periods, default=None)
    while start is not None and start <= current:
        sums = periods.get(start) or Sums()  # periods without expenses are listed too
        rows.append(
            {
                "start": start.isoformat(),
                "total_cents": sums.total,
                "untagged_cents": sums.by_tag[UNTAGGED],
                "tag_cents": [sums.by_tag[tag_id] for tag_id in tag_ids],
            }
        )
        start = _next_start(start, granularity)
    rows.reverse()
    # "tag_cents" in each row is in the order of "tag_ids".
    return jsonify(granularity=granularity, tag_ids=tag_ids, rows=rows)


def _selected_tag_ids():
    own = [tag.id for tag in user_tags()]
    value = request.args.get("tags")
    if value is None:
        return own
    try:
        wanted = {int(tag_id) for tag_id in value.split(",") if tag_id.strip()}
    except ValueError:
        raise ApiError("Tags must be a comma-separated list of tag ids.")
    return [tag_id for tag_id in own if tag_id in wanted]
