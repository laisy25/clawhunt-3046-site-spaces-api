"""OpenAPI 契约：端点、参数、错误码、结构字段，并校验仓库里的导出文件不过期。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_openapi_documents_both_endpoints(pg):
    spec = pg.app.openapi()
    assert "/api/site/spaces" in spec["paths"]
    assert "/api/site/spaces/{slug}" in spec["paths"]

    list_op = spec["paths"]["/api/site/spaces"]["get"]
    params = {param["name"]: param for param in list_op["parameters"]}
    assert {"space_type", "capacity", "page", "page_size"} <= set(params)
    assert params["space_type"]["in"] == "query"
    assert params["page_size"]["schema"].get("default") is None
    assert "422" in list_op["responses"]

    detail_op = spec["paths"]["/api/site/spaces/{slug}"]["get"]
    assert {param["name"] for param in detail_op["parameters"]} >= {"slug"}
    assert "404" in detail_op["responses"]


def test_list_response_schema_carries_contract_fields(pg):
    schemas = pg.app.openapi()["components"]["schemas"]
    props = set(schemas["SpaceListItem"]["properties"])
    assert {
        "slug",
        "name",
        "space_type",
        "capacity_min",
        "capacity_max",
        "summary",
        "cover",
        "facility_codes",
    } <= props
    assert {"url", "width", "height"} <= set(schemas["Cover"]["properties"])
    assert {"items", "page", "page_size", "total", "total_pages", "has_next"} <= set(
        schemas["SpacePage"]["properties"]
    )


def test_detail_response_schema_carries_gallery_facilities_and_recommendations(pg):
    schemas = pg.app.openapi()["components"]["schemas"]
    detail = set(schemas["SpaceDetail"]["properties"])
    assert {"slug", "name", "space_type", "summary", "detail", "cover", "gallery", "facilities", "recommendations"} <= detail
    assert {"code", "name_zh", "name_en", "category", "icon"} <= set(schemas["FacilityItem"]["properties"])
    assert {"url", "width", "height", "sort_order", "alt"} <= set(schemas["GalleryItem"]["properties"])


def test_committed_openapi_json_matches_application(pg):
    path = ROOT / "docs" / "openapi.json"
    assert path.exists(), "docs/openapi.json 缺失，先运行 python scripts/export_openapi.py"
    committed = json.loads(path.read_text(encoding="utf-8"))
    assert committed == pg.app.openapi()


def test_committed_openapi_markdown_mentions_both_endpoints():
    text = (ROOT / "docs" / "openapi.md").read_text(encoding="utf-8")
    assert "GET /api/site/spaces" in text
    assert "GET /api/site/spaces/{slug}" in text
    assert "space_type" in text
    assert "404" in text


def test_healthz_reports_ok(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
