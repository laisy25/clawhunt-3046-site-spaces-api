"""初始表结构：space / space_image / space_facility / facility_dict

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-06
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "space",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("space_type", sa.String(length=32), nullable=False),
        sa.Column("capacity_min", sa.Integer(), nullable=False),
        sa.Column("capacity_max", sa.Integer(), nullable=False),
        sa.Column("summary", sa.String(length=200), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="draft"),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", sa.String(length=64), nullable=False, server_default="system"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("capacity_min >= 0", name="ck_space_capacity_min_non_negative"),
        sa.CheckConstraint("capacity_max >= capacity_min", name="ck_space_capacity_range"),
        sa.PrimaryKeyConstraint("id", name="pk_space"),
        sa.UniqueConstraint("org_id", "site_id", "slug", name="uq_space_org_site_slug"),
    )
    op.create_index(
        "ix_space_public_list",
        "space",
        ["org_id", "site_id", "status", "space_type", "sort_order"],
        unique=False,
    )
    op.create_index("ix_space_published_at", "space", ["published_at"], unique=False)

    op.create_table(
        "facility_dict",
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name_zh", sa.String(length=60), nullable=False),
        sa.Column("name_en", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("category", sa.String(length=32), nullable=False, server_default="general"),
        sa.Column("icon", sa.String(length=40), nullable=False, server_default=""),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("code", name="pk_facility_dict"),
    )

    op.create_table(
        "space_image",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("space_id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.String(length=500), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("alt", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_cover", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", sa.String(length=64), nullable=False, server_default="system"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("width > 0", name="ck_space_image_width_positive"),
        sa.CheckConstraint("height > 0", name="ck_space_image_height_positive"),
        sa.ForeignKeyConstraint(["space_id"], ["space.id"], name="fk_space_image_space", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_space_image"),
    )
    op.create_index("ix_space_image_order", "space_image", ["space_id", "sort_order"], unique=False)

    op.create_table(
        "space_facility",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("space_id", sa.Uuid(), nullable=False),
        sa.Column("facility_code", sa.String(length=40), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_by", sa.String(length=64), nullable=False, server_default="system"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(
            ["space_id"], ["space.id"], name="fk_space_facility_space", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_space_facility"),
        sa.UniqueConstraint("space_id", "facility_code", name="uq_space_facility_code"),
    )
    op.create_index("ix_space_facility_space", "space_facility", ["space_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_space_facility_space", table_name="space_facility")
    op.drop_table("space_facility")
    op.drop_index("ix_space_image_order", table_name="space_image")
    op.drop_table("space_image")
    op.drop_table("facility_dict")
    op.drop_index("ix_space_published_at", table_name="space")
    op.drop_index("ix_space_public_list", table_name="space")
    op.drop_table("space")
