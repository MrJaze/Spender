from datetime import date

import pytest

from app.expenses import parse_amount


def add_tag(client, name="Food", color="#D64545"):
    response = client.post("/api/tags", json={"name": name, "color": color})
    assert response.status_code == 201, response.json
    return response.json["tag"]


def add_expense(client, **fields):
    body = {"title": "Lunch", "amount": "12,50", "date": "2026-12-01", **fields}
    response = client.post("/api/expenses", json=body)
    assert response.status_code == 201, response.json
    return response.json["expense"]


def expenses(client):
    return client.get("/api/expenses").json["expenses"]


@pytest.mark.parametrize(
    "value, cents",
    [
        ("12,50", 1250),
        ("12.50", 1250),
        ("12,5", 1250),
        ("12", 1200),
        ("0,01", 1),
        (" 1 234,56 € ", 123456),
        ("19,99", 1999),
        ("9999999,99", 999_999_999),
    ],
)
def test_parse_amount(value, cents):
    assert parse_amount(value) == (cents, None)


@pytest.mark.parametrize(
    "value", ["", "0", "0,00", "-5", "abc", "1.234", "1,2,3", ",50", "12,", "1e3", "10000000"]
)
def test_parse_amount_rejects(value):
    cents, error = parse_amount(value)
    assert cents is None and error


def test_tag_crud(register):
    client = register()
    tag = add_tag(client, "  Eating   out ")
    assert (tag["name"], tag["color"]) == ("Eating out", "#d64545")
    url = f"/api/tags/{tag['id']}"
    assert client.put(url, json={"name": "eating out", "color": "#000000"}).status_code == 200
    assert client.get("/api/tags").json["tags"] == [
        {"id": tag["id"], "name": "eating out", "color": "#000000"}
    ]
    assert client.delete(url).status_code == 200
    assert client.get("/api/tags").json["tags"] == []


@pytest.mark.parametrize(
    "change, field",
    [
        ({"name": "FOOD"}, "name"),
        ({"name": " "}, "name"),
        ({"name": "x" * 31}, "name"),
        ({"color": "red"}, "color"),
        ({"color": "#12345"}, "color"),
    ],
)
def test_tag_validation(register, change, field):
    client = register()
    add_tag(client)
    response = client.post("/api/tags", json={"name": "New", "color": "#123456", **change})
    assert response.status_code == 400
    assert list(response.json["fields"]) == [field]


def test_tag_names_are_unique_per_user_only(register):
    add_tag(register())
    add_tag(register("bob", "bob@example.com"))


def test_expense_crud_and_order(register):
    client = register()
    tag = add_tag(client)
    old = add_expense(client, title="Old", date="2026-11-01")
    first = add_expense(client, title="First")
    second = add_expense(client, title="Second", tag_ids=[tag["id"]])
    assert [e["title"] for e in expenses(client)] == ["Second", "First", "Old"]
    assert second["amount_cents"] == 1250 and second["tag_ids"] == [tag["id"]]

    changed = client.put(
        f"/api/expenses/{old['id']}",
        json={"title": "Newest", "amount": "3", "date": "2026-12-02", "tag_ids": [tag["id"]]},
    )
    assert changed.status_code == 200
    assert expenses(client)[0] == {
        "id": old["id"],
        "title": "Newest",
        "amount_cents": 300,
        "date": "2026-12-02",
        "tag_ids": [tag["id"]],
    }
    assert client.delete(f"/api/expenses/{first['id']}").status_code == 200
    assert [e["title"] for e in expenses(client)] == ["Newest", "Second"]
    assert client.delete(f"/api/expenses/{first['id']}").status_code == 404


def test_date_defaults_to_today(register):
    response = register().post("/api/expenses", json={"title": "Tea", "amount": "2"})
    assert response.json["expense"]["date"] == date.today().isoformat()


def test_expense_validation(register):
    response = register().post(
        "/api/expenses", json={"title": " ", "amount": "0", "date": "2026-02-30", "tag_ids": 1}
    )
    assert response.status_code == 400
    assert set(response.json["fields"]) == {"title", "amount", "date", "tag_ids"}


def test_deleting_a_tag_keeps_its_expenses(register):
    client = register()
    food, work = add_tag(client), add_tag(client, "Work")
    add_expense(client, tag_ids=[food["id"], work["id"]])
    add_expense(client, tag_ids=[food["id"]])
    client.delete(f"/api/tags/{food['id']}")
    assert [e["tag_ids"] for e in expenses(client)] == [[], [work["id"]]]
    # SQLite may reuse the id: a new tag must not inherit the old one's expenses.
    add_tag(client, "New")
    assert [e["tag_ids"] for e in expenses(client)] == [[], [work["id"]]]


def test_users_cannot_touch_each_others_data(register):
    anna, bob = register(), register("bob", "bob@example.com")
    tag = add_tag(anna)
    expense = add_expense(anna, tag_ids=[tag["id"]])
    assert bob.get("/api/tags").json["tags"] == [] and expenses(bob) == []
    for url in (f"/api/tags/{tag['id']}", f"/api/expenses/{expense['id']}"):
        assert bob.put(url, json={}).status_code == 404
        assert bob.delete(url).status_code == 404
    assert add_expense(bob, tag_ids=[tag["id"], "x", None])["tag_ids"] == []
    assert expenses(anna) == [expense]
