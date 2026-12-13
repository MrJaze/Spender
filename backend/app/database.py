"""Creates the database, or updates an existing one to the current models."""
from pathlib import Path

from flask_migrate import Migrate, stamp, upgrade
from sqlalchemy import inspect

from .extensions import db

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"
BASELINE = "0001"

migrate = Migrate(directory=str(MIGRATIONS_DIR))


def update_database():
    tables = inspect(db.engine).get_table_names()
    if "users" in tables and "alembic_version" not in tables:
        # Created before there were migrations: it already has the first version.
        stamp(revision=BASELINE)
    upgrade()
