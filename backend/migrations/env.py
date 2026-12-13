"""Runs the migrations. Called by app/database.py on startup and by `flask db`."""
from alembic import context
from flask import current_app

db = current_app.extensions["migrate"].db

with db.engine.connect() as connection:
    # SQLite changes most things by rebuilding the table. With foreign keys on,
    # dropping the old table would delete everything that refers to it.
    is_sqlite = connection.dialect.name == "sqlite"
    if is_sqlite:
        connection.exec_driver_sql("PRAGMA foreign_keys = OFF")
        connection.commit()
    context.configure(
        connection=connection, target_metadata=db.metadata, render_as_batch=True
    )
    with context.begin_transaction():
        context.run_migrations()
    if is_sqlite:
        connection.commit()
        connection.exec_driver_sql("PRAGMA foreign_keys = ON")
