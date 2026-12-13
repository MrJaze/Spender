from flask import Flask, request
from flask_login import current_user

from . import account, auth, expenses, tags
from .config import load_config
from .errors import auth_required_error, register_error_handlers
from .extensions import db, login_manager


def create_app(overrides=None):
    app = Flask(__name__, static_folder=None)
    app.config.update(load_config())
    app.config.update(overrides or {})

    db.init_app(app)
    login_manager.init_app(app)
    register_error_handlers(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(account.bp)
    app.register_blueprint(tags.bp)
    app.register_blueprint(expenses.bp)

    @app.before_request
    def require_login():
        # Deny by default, so a new endpoint can't be left open by accident.
        if request.blueprint != "auth" and not current_user.is_authenticated:
            raise auth_required_error()

    with app.app_context():
        db.create_all()  # creates the SQLite file and any missing tables
    return app
