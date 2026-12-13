from flask import Flask, request
from flask_login import current_user

from . import account, admin, auth, expenses, frontend, stats, tags
from .config import load_config
from .database import migrate, update_database
from .errors import auth_required_error, register_error_handlers
from .extensions import db, login_manager


# Blueprints that work without being logged in.
PUBLIC_BLUEPRINTS = {"auth", "frontend"}


def create_app(overrides=None):
    app = Flask(__name__, static_folder=None)
    app.config.update(load_config())
    app.config.update(overrides or {})

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    register_error_handlers(app)
    app.register_blueprint(frontend.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(account.bp)
    app.register_blueprint(tags.bp)
    app.register_blueprint(expenses.bp)
    app.register_blueprint(stats.bp)
    app.register_blueprint(admin.bp)
    app.cli.add_command(admin.create_admin)

    @app.before_request
    def require_login():
        # Deny by default, so a new endpoint can't be left open by accident.
        if request.blueprint not in PUBLIC_BLUEPRINTS and not current_user.is_authenticated:
            raise auth_required_error()

    with app.app_context():
        update_database()
    return app
