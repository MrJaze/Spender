from test_auth import login, me


def test_appearance_is_stored_per_user(register, client):
    anna, bob = register(), register("bob", "bob@example.com")
    response = anna.patch("/api/account", json={"theme": "dark", "accent": "green"})
    assert response.status_code == 200
    user = login(client).json["user"]
    assert (user["theme"], user["accent"]) == ("dark", "green")
    assert (me(bob)["theme"], me(bob)["accent"]) == ("light", "purple")


def test_rejects_unknown_appearance(register):
    client = register()
    for body in ({"theme": "neon"}, {"accent": "pink"}, {"accent": ["red"]}):
        assert client.patch("/api/account", json=body).status_code == 400


def test_change_username_and_email(register):
    anna = register()
    register("bob", "bob@example.com")
    taken = anna.patch("/api/account", json={"username": "Bob", "email": "BOB@example.com"})
    assert set(taken.json["fields"]) == {"username", "email"}
    # Keeping your own values (or changing only their case) is allowed.
    ok = anna.patch("/api/account", json={"username": "Anna", "email": "a@example.com"})
    assert ok.status_code == 200
    assert (me(anna)["username"], me(anna)["email"]) == ("Anna", "a@example.com")


def test_change_password(register, client):
    anna = register()
    login(client)
    body = {"password": "new-password", "confirm_password": "new-password"}
    wrong = anna.post("/api/account/password", json={**body, "current_password": "nope"})
    assert list(wrong.json["fields"]) == ["current_password"]
    ok = anna.post("/api/account/password", json={**body, "current_password": "password1"})
    assert ok.status_code == 200
    assert me(anna) is not None  # this device stays logged in
    assert me(client) is None  # others don't
    assert login(client, password="new-password").status_code == 200
