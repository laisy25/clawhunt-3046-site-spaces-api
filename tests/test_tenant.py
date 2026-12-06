"""租户解析：网关头优先，缺省回落到环境配置。"""

from __future__ import annotations

from scripts.seed import ORG_B, SITE_B

LIST_URL = "/api/site/spaces"


def test_default_tenant_hides_other_org_and_site(client):
    slugs = {item["slug"] for item in client.get(LIST_URL, params={"page_size": 50}).json()["items"]}
    assert "other-org-space" not in slugs
    assert "other-site-space" not in slugs


def test_headers_switch_tenant(client):
    response = client.get(LIST_URL, headers={"X-Org-Id": str(ORG_B), "X-Site-Id": str(SITE_B)})
    assert response.status_code == 200
    body = response.json()
    # ORG_B / SITE_B 下只有 other-org-space 这一条（site 为 SITE_A）不匹配，
    # 因此按 org 过滤后应只剩该租户自己的空间；当前数据集里 ORG_B 只在 SITE_A 有数据。
    other = client.get(
        LIST_URL, headers={"X-Org-Id": str(ORG_B)}, params={"page_size": 50}
    ).json()
    assert other["total"] == 1
    assert other["items"][0]["slug"] == "other-org-space"
    assert body["total"] == 0


def test_detail_respects_tenant_headers(client):
    ok = client.get("/api/site/spaces/other-org-space", headers={"X-Org-Id": str(ORG_B)})
    assert ok.status_code == 200
    assert ok.json()["slug"] == "other-org-space"
    hidden = client.get("/api/site/spaces/other-org-space")
    assert hidden.status_code == 404


def test_invalid_tenant_header_returns_422(client):
    response = client.get(LIST_URL, headers={"X-Org-Id": "not-a-uuid"})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_TENANT_HEADER"
