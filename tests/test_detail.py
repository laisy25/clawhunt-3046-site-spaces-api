"""详情接口：图集顺序、设施中文名、相邻推荐与 404 口径。"""

from __future__ import annotations

DETAIL_URL = "/api/site/spaces/{slug}"


def test_detail_returns_contract_fields(client):
    response = client.get(DETAIL_URL.format(slug="meeting-blue"))
    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == "meeting-blue"
    assert body["name"] == "蓝湾会议室"
    assert body["space_type"] == "meeting_room"
    assert body["space_type_label"] == "会议室"
    assert (body["capacity_min"], body["capacity_max"]) == (6, 12)
    assert body["summary"]
    assert body["detail"]
    assert set(body) >= {
        "slug",
        "name",
        "space_type",
        "capacity_min",
        "capacity_max",
        "summary",
        "cover",
        "gallery",
        "facilities",
        "recommendations",
    }


def test_detail_gallery_sorted_by_sort_order_and_cover_is_flagged_image(client):
    body = client.get(DETAIL_URL.format(slug="meeting-blue")).json()
    assert [image["sort_order"] for image in body["gallery"]] == [10, 20, 30, 40]
    assert [image["url"].rsplit("/", 1)[-1] for image in body["gallery"]] == [
        "meeting-blue-2.jpg",
        "meeting-blue-4.jpg",
        "meeting-blue-1.jpg",
        "meeting-blue-3.jpg",
    ]
    assert body["cover"] == {
        "url": "https://cdn.example.test/spaces/meeting-blue/meeting-blue-2.jpg",
        "width": 1600,
        "height": 900,
    }
    assert body["cover"]["url"] == body["gallery"][0]["url"]
    for image in body["gallery"]:
        assert image["width"] > 0 and image["height"] > 0


def test_detail_facilities_have_chinese_names_ordered_by_dictionary(client):
    body = client.get(DETAIL_URL.format(slug="meeting-blue")).json()
    assert [item["code"] for item in body["facilities"]] == [
        "wifi",
        "projector",
        "video_conf",
        "whiteboard",
        "coffee",
        "air_con",
    ]
    assert [item["name_zh"] for item in body["facilities"]] == [
        "无线网络",
        "投影仪",
        "视频会议",
        "白板",
        "咖啡机",
        "中央空调",
    ]
    for item in body["facilities"]:
        assert item["name_zh"] != item["code"]
        assert item["category"] != "unknown"


def test_detail_recommends_two_adjacent_spaces_of_same_type(client):
    body = client.get(DETAIL_URL.format(slug="meeting-blue")).json()
    assert [item["slug"] for item in body["recommendations"]] == ["meeting-amber", "meeting-coral"]
    for item in body["recommendations"]:
        assert item["space_type"] == "meeting_room"
        assert item["slug"] != "meeting-blue"
        assert item["cover"] is not None


def test_detail_recommendation_capacity_can_be_smaller_than_current(client):
    """相邻推荐按 sort_order 相邻，不按容量筛选，避免详情页推荐被清空。"""

    body = client.get(DETAIL_URL.format(slug="meeting-coral")).json()
    assert [item["slug"] for item in body["recommendations"]] == ["meeting-blue", "meeting-dune"]


def test_detail_only_space_of_its_type_has_no_recommendation(client):
    body = client.get(DETAIL_URL.format(slug="office-isle")).json()
    assert body["recommendations"] == []


def test_detail_first_of_type_fills_recommendations_from_following_side(client):
    """排序首位没有前一个，两个推荐都从后面取。"""

    body = client.get(DETAIL_URL.format(slug="meeting-amber")).json()
    assert [item["slug"] for item in body["recommendations"]] == ["meeting-blue", "meeting-coral"]


def test_detail_last_of_type_fills_recommendations_from_previous_side(client, dataset):
    """排序末位没有后一个，两个推荐都从前面取，且不会推荐自己。"""

    rooms = [
        item
        for item in dataset
        if item.status == "published"
        and not item.deleted
        and item.days_published_ago >= 0
        and item.space_type == "meeting_room"
    ]
    ordered = sorted(rooms, key=lambda item: (item.sort_order, item.slug))
    last = ordered[-1]
    expected = [item.slug for item in ordered[-3:-1][::-1]]

    body = client.get(DETAIL_URL.format(slug=last.slug)).json()
    assert [item["slug"] for item in body["recommendations"]] == expected
    assert last.slug not in [item["slug"] for item in body["recommendations"]]


def test_detail_unknown_facility_code_falls_back_to_code(client):
    body = client.get(DETAIL_URL.format(slug="mixed-facility-space")).json()
    by_code = {item["code"]: item for item in body["facilities"]}
    assert by_code["sky_deck"]["name_zh"] == "sky_deck"
    assert by_code["sky_deck"]["category"] == "unknown"
    assert by_code["wifi"]["name_zh"] == "无线网络"


def test_detail_unpublished_draft_space_returns_404(client):
    """验收 3（其一）：未发布空间的 slug 返回 404。"""

    response = client.get(DETAIL_URL.format(slug="draft-space"))
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "SPACE_NOT_FOUND"


def test_detail_unknown_slug_returns_404(client):
    """验收 3（其二）：不存在的 slug 返回 404。"""

    response = client.get(DETAIL_URL.format(slug="no-such-space"))
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "SPACE_NOT_FOUND"


def test_detail_archived_space_returns_404(client):
    assert client.get(DETAIL_URL.format(slug="archived-space")).status_code == 404


def test_detail_scheduled_space_returns_404(client):
    assert client.get(DETAIL_URL.format(slug="scheduled-space")).status_code == 404


def test_detail_soft_deleted_space_returns_404(client):
    assert client.get(DETAIL_URL.format(slug="deleted-space")).status_code == 404


def test_detail_other_tenant_space_returns_404(client):
    assert client.get(DETAIL_URL.format(slug="other-org-space")).status_code == 404
    assert client.get(DETAIL_URL.format(slug="other-site-space")).status_code == 404


def test_detail_404_payload_is_stable(client):
    body = client.get(DETAIL_URL.format(slug="nope")).json()
    assert body["detail"]["code"] == "SPACE_NOT_FOUND"
    assert body["detail"]["slug"] == "nope"
    assert body["detail"]["message"]
