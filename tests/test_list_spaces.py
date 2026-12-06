"""列表接口：类型筛选、容量口径、封面与设施码。"""

from __future__ import annotations

from typing import Iterable

import pytest

from scripts.seed import ORG_A, SITE_A, SpaceSeed, build_dataset

LIST_URL = "/api/site/spaces"


def visible(dataset: Iterable[SpaceSeed], *, space_types=None, capacity=None) -> list[str]:
    """与后端同一口径的期望集合（已发布、未删除、未到排期、同租户同站点）。"""

    types = set(space_types or [])
    slugs: list[str] = []
    for item in dataset:
        if item.status != "published" or item.deleted or item.days_published_ago < 0:
            continue
        if item.org_id != ORG_A or item.site_id != SITE_A:
            continue
        if types and item.space_type not in types:
            continue
        if capacity is not None and item.capacity_max < capacity:
            continue
        slugs.append(item.slug)
    return slugs


def test_list_returns_default_page_of_twelve(client, dataset):
    body = client.get(LIST_URL).json()
    assert body["page"] == 1
    assert body["page_size"] == 12
    assert len(body["items"]) == 12
    assert body["total"] == 67
    assert body["total_pages"] == 6
    assert body["has_next"] is True
    assert body["items"][0]["slug"] == "meeting-amber"


def test_list_meeting_room_capacity_ten_only_returns_rooms_that_fit(client, dataset):
    """验收 1：space_type=meeting_room 且 capacity=10 时，只返回 capacity_max >= 10 的会议室。"""

    expected = visible(dataset, space_types=["meeting_room"], capacity=10)
    body = client.get(LIST_URL, params={"space_type": "meeting_room", "capacity": 10, "page_size": 50}).json()

    assert body["total"] == len(expected) == 11
    assert {item["slug"] for item in body["items"]} == set(expected)
    for item in body["items"]:
        assert item["space_type"] == "meeting_room"
        assert item["capacity_max"] >= 10
    # 上限 8 人的晨光会议室与两个 8 人批量样本必须被排除；上限刚好 10 的样本必须留下。
    returned = {item["slug"] for item in body["items"]}
    assert {"meeting-amber", "gen-020", "gen-040"} & returned == set()
    assert "gen-030" in returned and "meeting-blue" in returned


def test_list_capacity_boundary_is_inclusive(client):
    eight = client.get(LIST_URL, params={"capacity": 8, "page_size": 50}).json()
    nine = client.get(LIST_URL, params={"capacity": 9, "page_size": 50}).json()
    assert "meeting-amber" in {item["slug"] for item in eight["items"]}
    assert "meeting-amber" not in {item["slug"] for item in nine["items"]}
    assert eight["total"] > nine["total"]


def test_list_repeated_space_type_params(client, dataset):
    expected = visible(dataset, space_types=["meeting_room", "event_hall"])
    body = client.get(
        LIST_URL,
        params=[("space_type", "meeting_room"), ("space_type", "event_hall"), ("page_size", "50")],
    ).json()
    assert {item["space_type"] for item in body["items"]} <= {"meeting_room", "event_hall"}
    assert {item["slug"] for item in body["items"]} == set(expected)


def test_list_comma_separated_space_type_equals_repeated(client):
    repeated = client.get(
        LIST_URL,
        params=[("space_type", "meeting_room"), ("space_type", "event_hall"), ("page_size", "50")],
    ).json()
    comma = client.get(LIST_URL, params={"space_type": "meeting_room,event_hall", "page_size": 50}).json()
    assert [item["slug"] for item in comma["items"]] == [item["slug"] for item in repeated["items"]]
    assert comma["total"] == repeated["total"]


def test_list_unknown_space_type_returns_422(client):
    response = client.get(LIST_URL, params={"space_type": "ballroom"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_SPACE_TYPE"


def test_list_empty_space_type_means_no_filter(client):
    body = client.get(LIST_URL, params={"space_type": "  ", "page_size": 50}).json()
    assert body["total"] == 67


def test_list_hides_draft_archived_scheduled_deleted_and_other_tenant(client):
    items: list[dict] = []
    page = 1
    while True:
        body = client.get(LIST_URL, params={"page": page, "page_size": 50}).json()
        items.extend(body["items"])
        if not body["has_next"]:
            break
        page += 1
    slugs = {item["slug"] for item in items}
    assert slugs == set(visible(build_dataset()))
    hidden = {
        "draft-space",
        "archived-space",
        "scheduled-space",
        "deleted-space",
        "other-org-space",
        "other-site-space",
    }
    assert slugs & hidden == set()
    assert len(items) == 67


def test_list_cover_dimensions_and_missing_cover(client):
    body = client.get(LIST_URL, params={"page_size": 50}).json()
    by_slug = {item["slug"]: item for item in body["items"]}
    assert by_slug["meeting-blue"]["cover"] == {
        "url": "https://cdn.example.test/spaces/meeting-blue/meeting-blue-2.jpg",
        "width": 1600,
        "height": 900,
    }
    assert by_slug["meeting-dune"]["cover"] is None


def test_list_facility_codes_follow_link_order(client):
    body = client.get(LIST_URL, params={"space_type": "meeting_room", "capacity": 12, "page_size": 50}).json()
    by_slug = {item["slug"]: item for item in body["items"]}
    assert by_slug["meeting-blue"]["facility_codes"] == [
        "wifi",
        "projector",
        "video_conf",
        "whiteboard",
        "air_con",
        "coffee",
    ]


def test_list_negative_capacity_returns_422(client):
    assert client.get(LIST_URL, params={"capacity": -1}).status_code == 422


def test_list_page_zero_returns_422(client):
    assert client.get(LIST_URL, params={"page": 0}).status_code == 422


def test_list_page_size_zero_is_clamped_to_one(client):
    body = client.get(LIST_URL, params={"page_size": 0}).json()
    assert body["page_size"] == 1
    assert len(body["items"]) == 1


def test_list_page_beyond_last_page_keeps_total(client):
    body = client.get(LIST_URL, params={"page": 9999, "page_size": 50}).json()
    assert body["items"] == []
    assert body["total"] == 67
    assert body["total_pages"] == 2
    assert body["has_next"] is False


def test_list_order_is_stable_and_follows_sort_order(client, dataset):
    first = client.get(LIST_URL, params={"page_size": 50}).json()["items"]
    second = client.get(LIST_URL, params={"page_size": 50}).json()["items"]
    assert [item["slug"] for item in first] == [item["slug"] for item in second]
    expected_order = [
        item.slug
        for item in sorted(
            (
                row
                for row in dataset
                if row.status == "published"
                and not row.deleted
                and row.days_published_ago >= 0
                and row.org_id == ORG_A
                and row.site_id == SITE_A
            ),
            key=lambda row: (row.sort_order, row.slug),
        )
    ]
    assert [item["slug"] for item in first] == expected_order[:50]


@pytest.mark.parametrize("space_type", ["meeting_room", "event_hall", "training_room", "lounge", "studio", "private_office"])
def test_list_each_declared_type_is_accepted(client, space_type):
    response = client.get(LIST_URL, params={"space_type": space_type})
    assert response.status_code == 200
    for item in response.json()["items"]:
        assert item["space_type"] == space_type
