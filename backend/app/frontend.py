"""Serves the built frontend, if there is one. In development Vite does this."""
from pathlib import Path

from flask import Blueprint, send_from_directory

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

bp = Blueprint("frontend", __name__)


@bp.get("/")
def index():
    # Always revalidated, so an update shows up on the next page load.
    return send_from_directory(DIST, "index.html", max_age=0)


@bp.get("/assets/<path:name>")
def asset(name):
    # File names contain a hash of their content, so they can be cached for good.
    return send_from_directory(DIST / "assets", name, max_age=365 * 24 * 60 * 60)
