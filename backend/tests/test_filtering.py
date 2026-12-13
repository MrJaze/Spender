"""Search and tag filters of GET /api/expenses, and how tag changes affect them."""
import pytest
from test_expenses import add_expense, add_tag


def titles(client, **params):
    response = client.get("/api/expenses", query_string=params)
    assert response.status_code == 200, response.json
    return [expense["title"] for expense in response.json["expenses"]]


@pytest.fixture
def anna(register):
    """Logged in, with the tags and expenses below. Tag ids are in `client.tags`."""
    client = register()
    client.tags = {name: add_tag(client, name)["id"] for name in ("Food", "Work", "Home")}
    for day, (title, tags) in enumerate(
        [
            ("Team lunch", ["Food", "Work"]),
            ("Groceries", ["Food", "Home"]),
            ("ŻÓŁTY ser", ["Food"]),
            ("100% juice", []),
        ],
        start=1,
    ):
        tag_ids = [client.tags[name] for name in tags]
        add_expense(client, title=title, date=f"2026-12-0{day}", tag_ids=tag_ids)
    return client


ALL = ["100% juice", "ŻÓŁTY ser", "Groceries", "Team lunch"]


@pytest.mark.parametrize(
    "search, expected",
    [
        ("", ALL),
        ("   ", ALL),
        ("LUNCH", ["Team lunch"]),
        ("  cer ", ["Groceries"]),
        ("żółty", ["ŻÓŁTY ser"]),
        ("%", ["100% juice"]),  # not a wildcard
        ("_", []),
        ("nothing like this", []),
    ],
)
def test_search(anna, search, expected):
    assert titles(anna, search=search) == expected


@pytest.mark.parametrize(
    "names, expected",
    [
        (["Food"], ["ŻÓŁTY ser", "Groceries", "Team lunch"]),
        (["Food", "Work"], ["Team lunch"]),
        (["Work", "Home"], []),
    ],
)
def test_expense_must_have_all_selected_tags(anna, names, expected):
    assert titles(anna, tag=[anna.tags[name] for name in names]) == expected


def test_search_and_tags_combine(anna):
    assert titles(anna, search="e", tag=anna.tags["Food"]) == [
        "ŻÓŁTY ser",
        "Groceries",
        "Team lunch",
    ]
    assert titles(anna, search="groc", tag=anna.tags["Food"]) == ["Groceries"]
    assert titles(anna, search="groc", tag=anna.tags["Work"]) == []


def test_bad_tag_filters(anna):
    assert titles(anna, tag=999) == []
    assert anna.get("/api/expenses?tag=food").status_code == 400


def test_filters_only_search_own_expenses(anna, register):
    bob = register("bob", "bob@example.com")
    assert titles(bob, search="lunch") == []
    assert titles(bob, tag=anna.tags["Food"]) == []


def test_renamed_tag_stays_on_its_expenses(anna):
    food = anna.tags["Food"]
    before = titles(anna, tag=food)
    response = anna.put(f"/api/tags/{food}", json={"name": "Meals", "color": "#112233"})
    assert response.status_code == 200
    names = {tag["id"]: tag["name"] for tag in anna.get("/api/tags").json["tags"]}
    assert names[food] == "Meals"
    assert titles(anna, tag=food) == before


def test_expenses_of_a_deleted_tag_can_still_be_found(anna):
    food = anna.tags["Food"]
    assert anna.delete(f"/api/tags/{food}").status_code == 200
    assert titles(anna) == ALL
    assert titles(anna, search="lunch") == ["Team lunch"]
    assert titles(anna, tag=anna.tags["Work"]) == ["Team lunch"]
    assert titles(anna, tag=food) == []
