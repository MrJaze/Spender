import pytest
from test_auth import login, me, request_reset, reset
from test_expenses import add_expense, expenses

PASSWORD = "admin-password"


def create_admin(app, password=PASSWORD):
    return app.test_cli_runner().invoke(args=["create-admin", "--password", password])


@pytest.fixture
def admin(app):
    assert create_admin(app).exit_code == 0
    client = app.test_client()
    assert login(client, "admin", PASSWORD).json["user"]["is_admin"] is True
    return client


def users(admin):
    return {user["username"]: user for user in admin.get("/api/admin/users").json["users"]}


def delete(admin, name="anna"):
    assert admin.delete(f"/api/admin/users/{users(admin)[name]['id']}").status_code == 200


def revive(admin, name="anna"):
    url = f"/api/admin/users/{users(admin)[name]['id']}/revive"
    assert admin.post(url).status_code == 200


def test_lists_users_with_logins_but_not_the_admin(admin, register, client):
    register()
    register("bob", "bob@example.com")
    listed = users(admin)
    assert list(listed) == ["anna", "bob"]
    anna = listed["anna"]
    assert anna["email"] == "anna@example.com"
    assert anna["first_login_at"].endswith("Z") and anna["last_login_at"].endswith("Z")
    assert anna["deleted_at"] is None
    assert not any("password" in key or "token" in key for key in anna)


def test_last_login_is_updated_and_first_login_stays(app, admin, register, client):
    from datetime import datetime

    from app.extensions import db
    from app.models import User

    register()
    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(username="anna"))
        user.created_at = user.last_login_at = datetime(2026, 1, 2, 3, 4, 5)
        db.session.commit()
    login(client, password="wrong-password")
    assert users(admin)["anna"]["last_login_at"] == "2026-01-02T03:04:05Z"
    login(client)
    assert users(admin)["anna"]["last_login_at"] > "2026-01-02T03:04:05Z"
    assert users(admin)["anna"]["first_login_at"] == "2026-01-02T03:04:05Z"


def test_only_the_admin_gets_in(admin, register, client):
    anna = register()
    user_id = me(anna)["id"]
    assert me(anna)["is_admin"] is False
    for other, status in ((anna, 403), (client, 401)):
        assert other.get("/api/admin/users").status_code == status
        assert other.delete(f"/api/admin/users/{user_id}").status_code == status
        assert other.post(f"/api/admin/users/{user_id}/revive").status_code == status


def test_deleted_user_is_logged_out_and_cannot_get_back_in(admin, register, client, capsys):
    anna = register()
    token = request_reset(client, capsys)
    delete(admin)
    assert users(admin)["anna"]["deleted_at"]
    assert me(anna) is None
    assert login(client).json["code"] == "deleted"
    assert login(client, password="wrong-password").json["code"] == "invalid_credentials"
    assert reset(client, token).json["code"] == "invalid_token"
    assert request_reset(client, capsys) is None
    body = {"username": "anna", "email": "anna@example.com"}
    body |= {"password": "password1", "confirm_password": "password1"}
    assert set(client.post("/api/auth/register", json=body).json["fields"]) == {
        "username",
        "email",
    }


def test_revived_user_gets_everything_back(admin, register, client):
    expense = add_expense(register())
    delete(admin)
    revive(admin)
    assert users(admin)["anna"]["deleted_at"] is None
    assert login(client).status_code == 200
    assert expenses(client) == [expense]


def test_admin_cannot_be_deleted_or_renamed(admin):
    assert admin.delete(f"/api/admin/users/{me(admin)['id']}").status_code == 404
    assert admin.delete("/api/admin/users/999").status_code == 404
    assert admin.patch("/api/account", json={"username": "boss"}).status_code == 400
    assert admin.patch("/api/account", json={"theme": "dark"}).status_code == 200


def test_nobody_can_register_as_admin(client, register):
    anna = register()
    body = {"password": "password1", "confirm_password": "password1", "email": "x@example.com"}
    for name in ("admin", "Admin", "ADMIN"):
        response = client.post("/api/auth/register", json={**body, "username": name})
        assert list(response.json["fields"]) == ["username"]
        assert anna.patch("/api/account", json={"username": name}).status_code == 400


def test_is_admin_cannot_be_set_through_the_api(client, register):
    anna = register()
    anna.patch("/api/account", json={"is_admin": True, "theme": "dark"})
    assert me(anna)["is_admin"] is False


def test_create_admin_command(app, admin, client, capsys):
    assert create_admin(app, "short").exit_code != 0
    assert "changed" in create_admin(app, "another-password").output
    assert me(admin) is None  # logged out by the new password
    assert login(client, "admin", PASSWORD).status_code == 401
    assert login(client, "admin", "another-password").status_code == 200
    assert request_reset(client, capsys, "admin@localhost") is None


def test_create_admin_leaves_a_normal_user_called_admin_alone(app, register, client):
    from app.extensions import db
    from app.models import User

    register()
    with app.app_context():
        db.session.scalar(db.select(User)).set_username("admin")
        db.session.commit()
    assert create_admin(app).exit_code != 0
    assert login(client, "admin").json["user"]["is_admin"] is False
