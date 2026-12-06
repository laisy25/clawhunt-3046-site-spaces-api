"""对运行中的服务做一次端到端冒烟，把三条验收的实测结果写进 evidence/smoke.json。

用法：
    uvicorn app.main:create_app --factory --port 8046 &
    BASE_URL=http://127.0.0.1:8046 python scripts/smoke.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    base_url = os.environ.get("BASE_URL", "http://127.0.0.1:8046")
    checks: list[dict] = []
    payloads: dict[str, object] = {}
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(name)

    # 本机回环，显式忽略系统代理（HTTP_PROXY 会把 127.0.0.1 也带走）。
    with httpx.Client(base_url=base_url, timeout=15.0, trust_env=False) as client:
        health = client.get("/healthz")
        check("healthz", health.status_code == 200 and health.json() == {"status": "ok"}, health.text)

        # 验收 1：meeting_room + capacity=10
        ac1 = client.get(
            "/api/site/spaces",
            params={"space_type": "meeting_room", "capacity": 10, "page_size": 50},
        )
        body = ac1.json()
        items = body["items"]
        types_ok = all(item["space_type"] == "meeting_room" for item in items)
        cap_ok = all(item["capacity_max"] >= 10 for item in items)
        excluded = {"meeting-amber", "gen-020", "gen-040"} & {item["slug"] for item in items}
        check(
            "AC1 meeting_room + capacity=10",
            ac1.status_code == 200 and types_ok and cap_ok and not excluded and body["total"] == 11,
            f"status={ac1.status_code} total={body['total']} types_ok={types_ok} capacity_ok={cap_ok} "
            f"excluded_hits={sorted(excluded)}",
        )
        payloads["ac1"] = {
            "total": body["total"],
            "slugs": [item["slug"] for item in items],
            "capacities": [[item["capacity_min"], item["capacity_max"]] for item in items],
        }

        # 验收 2：page_size=100 -> 最多 50
        ac2 = client.get("/api/site/spaces", params={"page_size": 100})
        body2 = ac2.json()
        check(
            "AC2 page_size=100 clamps to 50",
            ac2.status_code == 200 and body2["page_size"] == 50 and len(body2["items"]) <= 50,
            f"page_size={body2['page_size']} returned={len(body2['items'])} total={body2['total']}",
        )
        payloads["ac2"] = {
            "page_size": body2["page_size"],
            "returned": len(body2["items"]),
            "total": body2["total"],
            "total_pages": body2["total_pages"],
        }

        # 验收 3：不存在 / 未发布 都是 404
        unknown = client.get("/api/site/spaces/does-not-exist")
        draft = client.get("/api/site/spaces/draft-space")
        check(
            "AC3 unknown and draft slug return 404",
            unknown.status_code == 404 and draft.status_code == 404,
            f"unknown={unknown.status_code} {unknown.text[:120]} | draft={draft.status_code} {draft.text[:120]}",
        )
        payloads["ac3"] = {
            "unknown": {"status": unknown.status_code, "body": unknown.json()},
            "draft": {"status": draft.status_code, "body": draft.json()},
        }

        # 详情：图集顺序、设施中文名、2 个同类型相邻推荐
        detail = client.get("/api/site/spaces/meeting-blue")
        detail_body = detail.json()
        gallery_orders = [image["sort_order"] for image in detail_body["gallery"]]
        facilities = [(item["code"], item["name_zh"]) for item in detail_body["facilities"]]
        recommendations = [item["slug"] for item in detail_body["recommendations"]]
        check(
            "detail gallery sorted by sort_order",
            gallery_orders == sorted(gallery_orders) == [10, 20, 30, 40],
            f"sort_orders={gallery_orders}",
        )
        check(
            "detail facilities have Chinese names from dictionary",
            all(name and name != code for code, name in facilities),
            f"facilities={facilities}",
        )
        check(
            "detail recommends 2 adjacent same-type spaces",
            len(recommendations) == 2 and recommendations == ["meeting-amber", "meeting-coral"],
            f"recommendations={recommendations}",
        )
        payloads["detail"] = {
            "slug": detail_body["slug"],
            "space_type_label": detail_body["space_type_label"],
            "cover": detail_body["cover"],
            "gallery": detail_body["gallery"],
            "facilities": facilities,
            "recommendations": recommendations,
        }

    report = {
        "base_url": base_url,
        "at": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
        "failures": failures,
        "payloads": payloads,
    }
    evidence_dir = ROOT / "evidence"
    evidence_dir.mkdir(exist_ok=True)
    (evidence_dir / "smoke.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    for item in checks:
        print(("PASS" if item["ok"] else "FAIL"), item["check"], "-", item["detail"])
    print("failures:", len(failures))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
