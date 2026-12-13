import secrets
from datetime import date, datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

THEMES = ("light", "dark")
ACCENTS = ("red", "blue", "purple", "green")


def _new_session_token():
    return secrets.token_urlsafe(32)


def now():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), nullable=False)
    # Case-folded username, so "Anna" and "anna" can't both be registered.
    username_key = db.Column(db.String(90), nullable=False, unique=True)
    email = db.Column(db.String(254), nullable=False, unique=True)  # always lowercase
    password_hash = db.Column(db.String(255), nullable=False)
    # Stored in login cookies instead of the id. Rotated with the password, which
    # signs out every other device.
    session_token = db.Column(
        db.String(64), nullable=False, unique=True, default=_new_session_token
    )
    theme = db.Column(db.String(10), nullable=False, default="light")
    accent = db.Column(db.String(10), nullable=False, default="purple")
    # Registering also logs in, so this is the first login too.
    created_at = db.Column(db.DateTime, nullable=False, default=now)
    last_login_at = db.Column(db.DateTime)
    is_admin = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    # Set while the user is in the admin's graveyard: all data is kept, but they
    # can't log in.
    deleted_at = db.Column(db.DateTime)

    def get_id(self):
        return self.session_token

    def set_username(self, username):
        self.username = username
        self.username_key = username.casefold()

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        self.sign_out_everywhere()

    def sign_out_everywhere(self):
        self.session_token = _new_session_token()

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "theme": self.theme,
            "accent": self.accent,
            "is_admin": self.is_admin,
        }


@login_manager.user_loader
def load_user(session_token):
    return db.session.scalar(
        db.select(User).filter_by(session_token=session_token, deleted_at=None)
    )


# Links tags by id, so a renamed tag shows its new name on every expense. Deleting
# either side removes only the link.
expense_tags = db.Table(
    "expense_tags",
    db.Column(
        "expense_id", db.ForeignKey("expenses.id", ondelete="CASCADE"), primary_key=True
    ),
    db.Column(
        "tag_id",
        db.ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    ),
)


class Tag(db.Model):
    __tablename__ = "tags"
    __table_args__ = (db.UniqueConstraint("user_id", "name_key"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = db.Column(db.String(30), nullable=False)
    # Case-folded name, so "Food" and "food" can't both exist.
    name_key = db.Column(db.String(90), nullable=False)
    color = db.Column(db.String(7), nullable=False)  # "#rrggbb", lowercase

    def set_name(self, name):
        self.name = name
        self.name_key = name.casefold()

    def to_dict(self):
        return {"id": self.id, "name": self.name, "color": self.color}


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(100), nullable=False)
    amount_cents = db.Column(db.Integer, nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime, nullable=False, default=now)

    tags = db.relationship(Tag, secondary=expense_tags, lazy="selectin")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "amount_cents": self.amount_cents,
            "date": self.date.isoformat(),
            "tag_ids": sorted(tag.id for tag in self.tags),
        }
