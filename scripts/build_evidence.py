"""生成仓库内的证据文件（全部 UTF-8 / LF）：

- evidence/tests.txt        `python -m pytest` 的完整输出（含末行 passed 汇总）
- evidence/pg-version.txt   实际使用的 PostgreSQL 版本与扩展
- evidence/alembic.txt      当前迁移版本与历史
- evidence/seed-summary.json 数据集构成（含公开口径的条数）

用法：DATABASE_URL=... TEST_DATABASE_URL=... python scripts/build_evidence.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.models import FacilityDict, Space, SpaceFacility, SpaceImage  # noqa: E402
from scripts.seed import ORG_A, SITE_A  # noqa: E402

EVIDENCE = ROOT / "evidence"


def run(args: list[str]) -> tuple[int, str]:
    completed = subprocess.run(
        args,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = (completed.stdout or "") + (completed.stderr or "")
    return completed.returncode, output


def write(name: str, content: str) -> None:
    (EVIDENCE / name).write_text(content, encoding="utf-8", newline="\n")


def main() -> int:
    EVIDENCE.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat()

    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL 未设置")

    # 1) pytest（不带 -q，汇总行是 `N passed`）
    code, output = run([sys.executable, "-m", "pytest"])
    write("tests.txt", f"$ python -m pytest\n# at {stamp}\n# exit code {code}\n\n{output}")
    print("tests.txt exit:", code)

    # 1b) 关键结论摘要：pytest 末行 + OpenAPI/字典重导出后的漂移检查
    passed_lines = [line.strip() for line in output.splitlines() if " passed" in line]
    pytest_line = passed_lines[-1] if passed_lines else "(未捕获 passed 行)"
    export_code, export_out = run([sys.executable, "scripts/export_openapi.py"])
    dict_code, dict_out = run([sys.executable, "scripts/export_facility_dict.py"])
    drift_code, drift_out = run(
        ["git", "diff", "--exit-code", "--", "docs/openapi.json", "docs/openapi.md", "docs/facility-dictionary.md"]
    )
    _, commit = run(["git", "rev-parse", "HEAD"])
    write(
        "verify.txt",
        "\n".join(
            [
                f"# at {stamp}",
                f"commit: {commit.strip() or '(not a git repo)'}",
                f"pytest: {pytest_line}",
                f"openapi export: exit {export_code} | {export_out.strip().splitlines()[-1] if export_out.strip() else ''}",
                f"dictionary export: exit {dict_code} | {dict_out.strip().splitlines()[-1] if dict_out.strip() else ''}",
                f"docs drift (git diff --exit-code): exit {drift_code}",
                drift_out.strip() or "(diff 为空：导出的文档与仓库内提交一致)",
                "",
            ]
        ),
    )
    print("verify.txt drift exit:", drift_code)

    # 2) PostgreSQL 版本与扩展
    engine = create_engine(url, future=True)
    with engine.connect() as connection:
        version = connection.scalar(text("SELECT version()"))
        database = connection.scalar(text("SELECT current_database()"))
        extensions = connection.scalar(
            text("SELECT string_agg(extname || ' ' || extversion, ', ' ORDER BY extname) FROM pg_extension")
        )
        encoding = connection.scalar(text("SHOW server_encoding"))
        collate = connection.scalar(
            text("SELECT datcollate FROM pg_database WHERE datname = current_database()")
        )
    write(
        "pg-version.txt",
        "\n".join(
            [
                f"# at {stamp}",
                f"database: {database}",
                f"version: {version}",
                f"encoding: {encoding}",
                f"lc_collate: {collate}",
                f"extensions: {extensions}",
                "",
            ]
        ),
    )

    # 3) Alembic 当前版本与历史
    code_current, current = run([sys.executable, "-m", "alembic", "current"])
    code_history, history = run([sys.executable, "-m", "alembic", "history"])
    write(
        "alembic.txt",
        f"$ python -m alembic current\n{current}\n"
        f"$ python -m alembic history\n{history}\n"
        f"# exit codes: current={code_current} history={code_history}\n",
    )

    # 4) 数据集构成与公开口径条数
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        total_spaces = session.scalar(select(func.count()).select_from(Space))
        published = session.scalar(
            select(func.count())
            .select_from(Space)
            .where(
                Space.org_id == ORG_A,
                Space.site_id == SITE_A,
                Space.status == "published",
                Space.published_at.is_not(None),
                Space.published_at <= func.now(),
                Space.deleted_at.is_(None),
            )
        )
        rows = session.execute(
            select(Space.space_type, func.count())
            .where(
                Space.org_id == ORG_A,
                Space.site_id == SITE_A,
                Space.status == "published",
                Space.published_at.is_not(None),
                Space.published_at <= func.now(),
                Space.deleted_at.is_(None),
            )
            .group_by(Space.space_type)
            .order_by(Space.space_type)
        ).all()
        summary = {
            "at": stamp,
            "database_url_host": url.split("@")[-1],
            "spaces_total": total_spaces,
            "spaces_public": published,
            "spaces_public_by_type": {space_type: count for space_type, count in rows},
            "images": session.scalar(select(func.count()).select_from(SpaceImage)),
            "facility_links": session.scalar(select(func.count()).select_from(SpaceFacility)),
            "facility_dictionary_entries": session.scalar(select(func.count()).select_from(FacilityDict)),
            "meeting_room_capacity_ge_10": session.scalar(
                select(func.count())
                .select_from(Space)
                .where(
                    Space.org_id == ORG_A,
                    Space.site_id == SITE_A,
                    Space.status == "published",
                    Space.published_at.is_not(None),
                    Space.published_at <= func.now(),
                    Space.deleted_at.is_(None),
                    Space.space_type == "meeting_room",
                    Space.capacity_max >= 10,
                )
            ),
        }
    write("seed-summary.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    engine.dispose()
    print("seed-summary:", summary["spaces_total"], "总 /", summary["spaces_public"], "公开")
    return 0 if code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
