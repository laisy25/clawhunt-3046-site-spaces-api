"""设施字典数据迁移：把 app/facility_dict.py 的 29 个设施码写进 facility_dict。

字典用迁移而不是 seed 脚本，是因为它属于 schema 的一部分：
任何环境跑完 ``alembic upgrade head`` 就应有中文名，不依赖是否执行过造数脚本。

Revision ID: 0002_facility_dict
Revises: 0001_initial
Create Date: 2026-12-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.facility_dict import FACILITIES

revision = "0002_facility_dict"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _table() -> sa.Table:
    return sa.table(
        "facility_dict",
        sa.column("code", sa.String),
        sa.column("name_zh", sa.String),
        sa.column("name_en", sa.String),
        sa.column("category", sa.String),
        sa.column("icon", sa.String),
        sa.column("sort_order", sa.Integer),
    )


def upgrade() -> None:
    op.bulk_insert(
        _table(),
        [
            {
                "code": entry.code,
                "name_zh": entry.name_zh,
                "name_en": entry.name_en,
                "category": entry.category,
                "icon": entry.icon,
                "sort_order": entry.sort_order,
            }
            for entry in FACILITIES
        ],
    )


def downgrade() -> None:
    codes = ", ".join("'" + entry.code.replace("'", "''") + "'" for entry in FACILITIES)
    op.execute(f"DELETE FROM facility_dict WHERE code IN ({codes})")
