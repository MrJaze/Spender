import re
import time

import pytest


def me(client):
    return client.get("/api/auth/me").json["user"]


def login(client, identifier="anna", password="password1"):
    return client.post(
        "/api/auth/login", json={"identifier": identifier, "password": password}
    )


def request_reset(client, capsys, email="anna@example.com"):
    capsys.readouterr()
    assert client.post("/api/auth/forgot-password", json={"email": email}).status_code == 200
    match = re.search(r"http://app\.test/\?reset_token=(\S+)", capsys.readouterr().out)
    return match and match.group(1)


def reset(client, token, password="new-password"):
    return client.post(
        "/api/auth/reset-password",
        json={"token": token, "password": password, "confirm_password": password},
    )


def test_register_logs_in_with_defaults(register):
    user = me(register())
    assert user["username"] == "anna"
    assert (user["theme"], user["accent"]) == ("light", "purple")


@pytest.mark.parametrize(
    "change, field",
    [
        ({"username": "ANNA"}, "username"),
        ({"username": "a@b.pl"}, "username"),
        ({"email": "Anna@Example.com"}, "email"),
        ({"email": "nope"}, "email"),
        ({"password": "short12", "confirm_password": "short12"}, "password"),
        ({"confirm_password": "different"}, "confirm_password"),
        ({"password": None}, "password"),
    ],
)
def test_register_validation(register, client, change, field):
    register()
    body = {
        "username": "bob",
        "email": "bob@example.com",
        "password": "password1",
        "confirm_password": "password1",
        **change,
    }
    response = client.post("/api/auth/register", json=body)
    assert response.status_code == 400
    assert list(response.json["fields"]) == [field]


@pytest.mark.parametrize("identifier", ["anna", "Anna", "ANNA@example.com"])
def test_login_by_username_or_email(register, client, identifier):
    register()
    assert login(client, identifier).status_code == 200
    assert me(client)["username"] == "anna"


def test_login_failures_look_the_same(register, client):
    register()
    wrong, unknown = login(client, password="wrong-one"), login(client, "nobody")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json == unknown.json


def test_login_survives_browser_restart(register):
    client = register()
    cookie = client.get_cookie("remember_token")
    assert 29 * 86400 < cookie.expires.timestamp() - time.time() < 31 * 86400
    client.delete_cookie("session")  # what closing the browser does
    assert me(client)["username"] == "anna"


def test_logout(register):
    client = register()
    client.post("/api/auth/logout")
    assert me(client) is None
    assert client.get_cookie("remember_token") is None


def test_other_endpoints_require_login(client):
    for path, method in [("/api/account", "PATCH"), ("/api/anything", "GET")]:
        response = client.open(path, method=method, json={})
        assert response.status_code == 401
        assert response.json["code"] == "auth_required"


def test_reset_password_is_single_use_and_signs_out(register, client, capsys):
    logged_in = register()
    token = request_reset(client, capsys)
    assert reset(client, token).status_code == 200
    assert me(logged_in) is None
    assert login(client, password="password1").status_code == 401
    assert login(client, password="new-password").status_code == 200
    assert reset(client, token, "another-one").json["code"] == "invalid_token"


def test_reset_token_expires(register, client, capsys, monkeypatch):
    register()
    token = request_reset(client, capsys)
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now + 3590)
    assert reset(client, token, "short").json["code"] == "validation"
    monkeypatch.setattr(time, "time", lambda: now + 3700)
    assert reset(client, token).json["code"] == "invalid_token"


def test_reset_rejects_garbage_and_hides_unknown_email(client, capsys):
    assert request_reset(client, capsys, "nobody@example.com") is None
    assert reset(client, "garbage").json["code"] == "invalid_token"
    assert reset(client, "").json["code"] == "invalid_token"


def test_smtp_is_used_when_configured(app, register, client, monkeypatch, capsys):
    register()
    app.config["SMTP_HOST"] = "smtp.test"
    sent = []
    monkeypatch.setattr("app.mail._deliver", lambda app, message: sent.append(message))
    assert request_reset(client, capsys) is None  # not printed
    for _ in range(50):
        if sent:
            break
        time.sleep(0.02)
    assert sent[0]["To"] == "anna@example.com"
    assert "http://app.test/?reset_token=" in sent[0].get_content()


def test_using_a_reset_link_ends_the_others(register, client, capsys):
    register()
    first, second = request_reset(client, capsys), request_reset(client, capsys)
    assert reset(client, first).status_code == 200
    # Using one link also ends the others that were already sent.
    assert reset(client, second).json["code"] == "invalid_token"
    assert reset(client, request_reset(client, capsys), "third-password").status_code == 200
    assert login(client, password="third-password").status_code == 200


def test_reset_link_dies_when_the_email_changes(register, client, capsys):
    anna = register()
    token = request_reset(client, capsys)
    anna.patch("/api/account", json={"email": "new@example.com"})
    assert reset(client, token).json["code"] == "invalid_token"


def test_altered_reset_token_is_rejected(register, client, capsys):
    register()
    payload, rest = request_reset(client, capsys).split(".", 1)
    assert reset(client, f"{payload}x.{rest}").json["code"] == "invalid_token"


def test_passwords_are_stored_hashed(app, register):
    from app.models import User

    register()
    with app.app_context():
        user = User.query.one()
        assert "password1" not in user.password_hash
        assert user.check_password("password1")


def test_errors_are_friendly_json(app, register):
    client = register()
    missing = client.get("/api/nope")
    assert (missing.status_code, missing.json["error"]) == (404, "We couldn't find that.")

    def broken():
        raise RuntimeError("secret detail")

    app.view_functions["tags.list_tags"] = broken
    app.config.update(TESTING=False, PROPAGATE_EXCEPTIONS=False)
    crashed = client.get("/api/tags")
    assert crashed.status_code == 500
    assert crashed.json["error"] == "Something went wrong. Please try again."
