"""Migrations run when the app starts, on the real data. These tests guard that."""
import sqlite3

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from flask_migrate import downgrade

from app import create_app
from app.extensions import db


def start(path):
    return create_app(
        {"TESTING": True, "SECRET_KEY": "test", "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}"}
    )


def test_migrations_match_the_models(app):
    # Fails after changing models.py without adding a migration (see README).
    with app.app_context(), db.engine.connect() as connection:
        context = MigrationContext.configure(connection)
        assert compare_metadata(context, db.metadata) == []


def test_database_from_before_migrations_keeps_its_data(tmp_path):
    path = tmp_path / "old.db"
    with start(path).app_context():
        downgrade(revision="0001")
        db.engine.dispose()
    old = sqlite3.connect(path)
    old.executescript(
        """
        DROP TABLE alembic_version;
        INSERT INTO users VALUES
          (1, 'anna', 'anna', 'anna@example.com', 'hash', 'token', 'dark', 'red',
           '2026-01-02 03:04:05.000000');
        INSERT INTO tags VALUES (1, 1, 'Food', 'food', '#cf3a3a');
        INSERT INTO expenses VALUES
          (1, 1, 'Lunch', 1250, '2026-01-02', '2026-01-02 03:04:05.000000');
        INSERT INTO expense_tags VALUES (1, 1);
        """
    )
    old.close()

    start(path)
    start(path)  # starting again changes nothing

    new = sqlite3.connect(path)
    assert new.execute("SELECT username, theme, is_admin, deleted_at FROM users").fetchall() == [
        ("anna", "dark", 0, None)
    ]
    for table in ("tags", "expenses", "expense_tags"):
        assert new.execute(f"SELECT count(*) FROM {table}").fetchone() == (1,)
