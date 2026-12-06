"""从 app/facility_dict.py 生成 docs/facility-dictionary.md（29 个设施码对照表）。

字典是详情页中文名的唯一来源；导出成 Markdown 是为了验收时能逐条核对，
避免只抽查 wifi / projector 两三个样例。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.facility_dict import FACILITIES  # noqa: E402

HEADER = """# 设施字典（{count} 个 code）

来源：`app/facility_dict.py`；由 `python scripts/export_facility_dict.py` 生成，勿手改。
数据库表 `facility_dict` 由 Alembic 迁移 `0002_facility_dict` 从同一份定义写入，详情接口左联该表取中文名；
字典缺某个 code 时接口把 `name_zh` 退回 code 本身（`category=unknown`），不会 500。

| code | 中文名 | 英文名 | 分类 | 图标 | 排序 |
| --- | --- | --- | --- | --- | --- |
"""


def render() -> str:
    lines = [HEADER.format(count=len(FACILITIES))]
    for entry in FACILITIES:
        lines.append(
            f"| `{entry.code}` | {entry.name_zh} | {entry.name_en} | {entry.category} | "
            f"`{entry.icon}` | {entry.sort_order} |"
        )
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    path = ROOT / "docs" / "facility-dictionary.md"
    path.write_text(render(), encoding="utf-8", newline="\n")
    print(f"written: {path} ({len(FACILITIES)} entries)")


if __name__ == "__main__":
    main()
