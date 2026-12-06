"""分页：默认值、50 条上限、翻页不重不漏。"""

from __future__ import annotations

LIST_URL = "/api/site/spaces"


def walk_pages(client, page_size: int) -> tuple[list[str], dict]:
    slugs: list[str] = []
    page = 1
    last: dict = {}
    while page <= 20:
        body = client.get(LIST_URL, params={"page": page, "page_size": page_size}).json()
        slugs.extend(item["slug"] for item in body["items"])
        last = body
        if not body["has_next"]:
            break
        page += 1
    return slugs, last


def test_page_size_hundred_is_clamped_to_fifty(client):
    """验收 2：page_size=100 时实际返回不超过 50 条。"""

    body = client.get(LIST_URL, params={"page_size": 100}).json()
    assert body["page_size"] == 50
    assert len(body["items"]) == 50
    assert body["total"] == 67
    assert body["total_pages"] == 2
    assert body["has_next"] is True


def test_page_size_fifty_one_is_clamped_to_fifty(client):
    body = client.get(LIST_URL, params={"page_size": 51}).json()
    assert body["page_size"] == 50
    assert len(body["items"]) == 50


def test_page_size_fifty_is_allowed_as_is(client):
    body = client.get(LIST_URL, params={"page_size": 50}).json()
    assert body["page_size"] == 50


def test_pages_cover_every_item_once(client):
    slugs, last = walk_pages(client, 10)
    assert len(slugs) == 67
    assert len(set(slugs)) == 67
    assert last["total"] == 67
    assert last["total_pages"] == 7
    assert last["has_next"] is False
    assert len(last["items"]) == 7


def test_second_page_continues_where_first_ends(client):
    first = client.get(LIST_URL, params={"page": 1, "page_size": 12}).json()
    second = client.get(LIST_URL, params={"page": 2, "page_size": 12}).json()
    assert first["has_next"] is True
    assert second["page"] == 2
    assert set(item["slug"] for item in first["items"]).isdisjoint(
        item["slug"] for item in second["items"]
    )
    assert first["items"][-1]["slug"] != second["items"][0]["slug"]


def test_filtered_pagination_keeps_total_consistent(client):
    body = client.get(LIST_URL, params={"space_type": "meeting_room", "capacity": 10, "page_size": 5}).json()
    assert body["total"] == 11
    assert body["total_pages"] == 3
    assert len(body["items"]) == 5
    last = client.get(
        LIST_URL,
        params={"space_type": "meeting_room", "capacity": 10, "page_size": 5, "page": 3},
    ).json()
    assert len(last["items"]) == 1
    assert last["has_next"] is False
