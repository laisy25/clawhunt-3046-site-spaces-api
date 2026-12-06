"""业务表：空间、图集、设施关联、设施字典。

统一字段约定（本单只用前四张表）：
id(UUID) / org_id / site_id / created_at / created_by / updated_at / deleted_at。
软删除用 deleted_at；公开接口一律带 ``deleted_at IS NULL``，不物理删除数据。
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Space(Base):
    __tablename__ = "space"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)

    slug: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    space_type: Mapped[str] = mapped_column(String(32), nullable=False)

    capacity_min: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    capacity_max: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="")

    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft", server_default="draft")
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # 列表与「相邻推荐」的稳定次序：sort_order 由运营排序，slug 兜底避免同序抖动。
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, default="system", server_default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    images: Mapped[list["SpaceImage"]] = relationship(
        back_populates="space", cascade="all, delete-orphan"
    )
    facility_links: Mapped[list["SpaceFacility"]] = relationship(
        back_populates="space", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("org_id", "site_id", "slug", name="uq_space_org_site_slug"),
        CheckConstraint("capacity_min >= 0", name="ck_space_capacity_min_non_negative"),
        CheckConstraint("capacity_max >= capacity_min", name="ck_space_capacity_range"),
        Index("ix_space_public_list", "org_id", "site_id", "status", "space_type", "sort_order"),
        Index("ix_space_published_at", "published_at"),
    )


class SpaceImage(Base):
    """图集。sort_order 决定详情页顺序，is_cover 标记列表封面。"""

    __tablename__ = "space_image"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    space_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE"), nullable=False
    )

    url: Mapped[str] = mapped_column(String(500), nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    alt: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_cover: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, default="system", server_default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    space: Mapped[Space] = relationship(back_populates="images")

    __table_args__ = (
        CheckConstraint("width > 0", name="ck_space_image_width_positive"),
        CheckConstraint("height > 0", name="ck_space_image_height_positive"),
        Index("ix_space_image_order", "space_id", "sort_order"),
    )


class SpaceFacility(Base):
    """空间与设施码的关联；中文名不在业务表里重复存，详情页按字典联查。"""

    __tablename__ = "space_facility"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    space_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("space.id", ondelete="CASCADE"), nullable=False
    )
    facility_code: Mapped[str] = mapped_column(String(40), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_by: Mapped[str] = mapped_column(String(64), nullable=False, default="system", server_default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    space: Mapped[Space] = relationship(back_populates="facility_links")

    __table_args__ = (
        UniqueConstraint("space_id", "facility_code", name="uq_space_facility_code"),
        Index("ix_space_facility_space", "space_id"),
    )


class FacilityDict(Base):
    """设施字典（后端唯一事实来源）：code -> 中文名 / 英文名 / 分类 / 图标。"""

    __tablename__ = "facility_dict"

    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    name_zh: Mapped[str] = mapped_column(String(60), nullable=False)
    name_en: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="general")
    icon: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
