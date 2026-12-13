from datetime import date

import pytest
from test_expenses import add_expense, add_tag

TODAY = "2026-12-13"  # a Sunday


@pytest.fixture
def anna(register):
    """Logged in, with the tags Food and Work; their ids are `client.food`, `client.work`."""
    client = register()
    client.food = add_tag(client, "Food")["id"]
    client.work = add_tag(client, "Work")["id"]
    return client


def add(client, day, amount, *tag_ids):
    return add_expense(client, date=day, amount=amount, tag_ids=list(tag_ids))


def month(client, today=TODAY):
    response = client.get("/api/stats/current-month", query_string={"today": today})
    assert response.status_code == 200, response.json
    return response.json


def buckets(client, today=TODAY):
    return [(b["tag_id"], b["amount_cents"]) for b in month(client, today)["buckets"]]


def stats(client, granularity="month", today=TODAY, **params):
    """Rows as (start, [cents per tag], untagged, total)."""
    response = client.get(
        "/api/stats", query_string={"granularity": granularity, "today": today, **params}
    )
    assert response.status_code == 200, response.json
    return [
        (row["start"], row["tag_cents"], row["untagged_cents"], row["total_cents"])
        for row in response.json["rows"]
    ]


# --- Current month ---


def test_month_counts_multi_tag_expenses_once_in_total_and_fully_per_tag(anna):
    add(anna, "2026-12-01", "10", anna.food, anna.work)
    add(anna, "2026-12-05", "5", anna.work)
    add(anna, "2026-12-06", "2,50")
    result = month(anna)
    assert (result["month"], result["count"], result["total_cents"]) == ("2026-12-01", 3, 1750)
    assert buckets(anna) == [(anna.work, 1500), (anna.food, 1000), (None, 250)]


def test_month_sorts_untagged_by_amount_too(anna):
    add(anna, "2026-12-01", "1", anna.food)
    add(anna, "2026-12-01", "9")
    assert buckets(anna) == [(None, 900), (anna.food, 100)]


def test_month_covers_exactly_the_calendar_month(anna):
    for day in ("2026-11-30", "2026-12-01", "2026-12-31", "2027-01-01", "2025-12-13"):
        add(anna, day, "1")
    assert month(anna)["total_cents"] == 200
    assert month(anna, "2027-01-31")["total_cents"] == 100  # across the year's end


def test_month_without_expenses(anna):
    add(anna, "2026-11-30", "1", anna.food)
    result = month(anna)
    assert (result["total_cents"], result["count"], result["buckets"]) == (0, 0, [])


def test_expenses_of_a_deleted_tag_become_untagged(anna):
    add(anna, "2026-12-01", "4", anna.food)
    add(anna, "2026-12-01", "3", anna.food, anna.work)
    anna.delete(f"/api/tags/{anna.food}")
    assert buckets(anna) == [(None, 400), (anna.work, 300)]
    assert month(anna)["total_cents"] == 700


# --- Statistics ---


def test_day(anna):
    add(anna, "2026-12-11", "1", anna.food)
    add(anna, "2026-12-11", "2", anna.food, anna.work)
    add(anna, "2026-12-13", "3")
    assert stats(anna, "day") == [
        ("2026-12-13", [0, 0], 300, 300),
        ("2026-12-12", [0, 0], 0, 0),  # days without expenses are listed
        ("2026-12-11", [300, 200], 0, 300),
    ]


def test_week_runs_from_monday_to_sunday(anna):
    add(anna, "2026-12-06", "1")  # Sunday
    add(anna, "2026-12-07", "2")  # Monday
    add(anna, "2026-12-13", "4")  # Sunday
    assert stats(anna, "week") == [
        ("2026-12-07", [0, 0], 600, 600),
        ("2026-11-30", [0, 0], 100, 100),
    ]
    assert stats(anna, "week", today="2026-12-14")[0] == ("2026-12-14", [0, 0], 0, 0)


def test_week_across_the_end_of_the_year(anna):
    add(anna, "2026-12-31", "1")  # Thursday
    add(anna, "2027-01-03", "2")  # Sunday
    add(anna, "2027-01-04", "4")  # Monday
    assert stats(anna, "week", today="2027-01-04") == [
        ("2027-01-04", [0, 0], 400, 400),
        ("2026-12-28", [0, 0], 300, 300),
    ]


def test_month(anna):
    add(anna, "2026-09-30", "1", anna.food)
    add(anna, "2026-10-01", "2", anna.food)
    add(anna, "2026-10-31", "4", anna.food, anna.work)
    add(anna, "2026-12-01", "8")
    assert stats(anna, "month") == [
        ("2026-12-01", [0, 0], 800, 800),
        ("2026-11-01", [0, 0], 0, 0),
        ("2026-10-01", [600, 400], 0, 600),
        ("2026-09-01", [100, 0], 0, 100),
    ]


def test_months_of_every_length_are_listed_once(anna):
    add(anna, "2023-12-31", "1")
    starts = [row[0] for row in stats(anna, "month", today="2025-01-31")]
    expected = ["2023-12-01"] + [f"2024-{m:02}-01" for m in range(1, 13)] + ["2025-01-01"]
    assert starts == expected[::-1]


def test_year(anna):
    add(anna, "2024-02-29", "1", anna.food)  # leap year
    add(anna, "2024-12-31", "2", anna.food, anna.work)
    add(anna, "2026-01-01", "4")
    assert stats(anna, "year") == [
        ("2026-01-01", [0, 0], 400, 400),
        ("2025-01-01", [0, 0], 0, 0),
        ("2024-01-01", [300, 200], 0, 300),
    ]


def test_periods_after_today_are_left_out(anna):
    add(anna, "2026-12-12", "1")
    add(anna, "2026-12-31", "2")  # later, but still this month
    add(anna, "2027-01-01", "4")
    assert [row[0] for row in stats(anna, "day")] == ["2026-12-13", "2026-12-12"]
    assert stats(anna, "month") == [("2026-12-01", [0, 0], 300, 300)]
    assert month(anna)["total_cents"] == 300  # the two views agree


def test_tag_selection_only_changes_the_tag_columns(anna):
    add(anna, "2026-12-01", "1", anna.food)
    add(anna, "2026-12-02", "2", anna.work)
    add(anna, "2026-12-03", "4")
    assert stats(anna) == [("2026-12-01", [100, 200], 400, 700)]
    assert stats(anna, tags=f"{anna.work}") == [("2026-12-01", [200], 400, 700)]
    assert stats(anna, tags=f"{anna.work},{anna.food}") == stats(anna)
    assert stats(anna, tags="") == [("2026-12-01", [], 400, 700)]
    assert stats(anna, tags="999") == [("2026-12-01", [], 400, 700)]


def test_defaults_to_months_until_the_servers_today(anna):
    add(anna, date.today().isoformat(), "1", anna.food)
    result = anna.get("/api/stats").json
    assert result["granularity"] == "month"
    assert result["tag_ids"] == [anna.food, anna.work]
    assert [row["start"] for row in result["rows"]] == [date.today().replace(day=1).isoformat()]


def test_no_expenses_means_no_rows(anna):
    assert stats(anna) == []


@pytest.mark.parametrize("query", ["granularity=hour", "tags=food", "today=tomorrow"])
def test_rejects_bad_parameters(anna, query):
    assert anna.get(f"/api/stats?{query}").status_code == 400


def test_only_own_expenses_are_counted(anna, register, client):
    add(anna, "2026-12-01", "1", anna.food)
    bob = register("bob", "bob@example.com")
    add(bob, "2026-12-01", "2")
    assert stats(bob, tags=f"{anna.food}") == [("2026-12-01", [], 200, 200)]
    assert month(bob)["total_cents"] == 200
    assert month(anna)["total_cents"] == 100
    for url in ("/api/stats", "/api/stats/current-month"):
        assert client.get(url).status_code == 401


def test_expense_year_must_be_plausible(anna):
    body = {"title": "Typo", "amount": "1", "date": "0026-12-01"}
    assert list(anna.post("/api/expenses", json=body).json["fields"]) == ["date"]
