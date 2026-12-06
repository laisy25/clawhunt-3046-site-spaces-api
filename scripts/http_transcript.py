"""抓取一次真实 HTTP 往返（请求行 + 状态 + 响应体），写入 evidence/http-transcript.txt。

用法：BASE_URL=http://127.0.0.1:8046 python scripts/http_transcript.py
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]

CASES = [
    ("AC1 列表筛选", "GET", "/api/site/spaces", {"space_type": "meeting_room", "capacity": 10, "page_size": 50}),
    ("AC2 page_size 上限", "GET", "/api/site/spaces", {"page_size": 100}),
    ("AC3 不存在的 slug", "GET", "/api/site/spaces/does-not-exist", None),
    ("AC3 未发布 slug", "GET", "/api/site/spaces/draft-space", None),
    ("详情", "GET", "/api/site/spaces/meeting-blue", None),
    ("未知类型", "GET", "/api/site/spaces", {"space_type": "ballroom"}),
    ("探活", "GET", "/healthz", None),
]


def main() -> int:
    base_url = os.environ.get("BASE_URL", "http://127.0.0.1:8046")
    lines = [f"# HTTP transcript  {datetime.now(timezone.utc).isoformat()}  base={base_url}", ""]
    with httpx.Client(base_url=base_url, timeout=15.0, trust_env=False) as client:
        for label, method, path, params in CASES:
            request = client.build_request(method, path, params=params)
            response = client.send(request)
            lines.append(f"## {label}")
            lines.append(f"> {method} {request.url.raw_path.decode()}")
            lines.append(f"< HTTP {response.status_code}  content-type: {response.headers.get('content-type')}")
            body = response.text
            try:
                pretty = json.dumps(json.loads(body), ensure_ascii=False, indent=2)
            except json.JSONDecodeError:
                pretty = body
            lines.append(pretty)
            lines.append("")
            print(label, response.status_code, len(body))
    evidence = ROOT / "evidence" / "http-transcript.txt"
    evidence.parent.mkdir(exist_ok=True)
    evidence.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("written:", evidence)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
