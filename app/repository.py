"""查询层：只做 SQL，不拼 HTTP 响应。

公开口径集中在 :func:`public_conditions`，列表/详情/推荐共用同一个过滤器，
避免某个入口漏掉 status / published_at / deleted_at 而把草稿泄露出去。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session

from .models import FacilityDict, Space, SpaceFacility, SpaceImage


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def public_conditions(org_id: uuid.UUID, site_id: uuid.UUID, now: datetime | None = None) -> list:
    """「已发布且未删除」的全部条件；所有公开查询都必须以它为基础。"""

    moment = now or utcnow()
    return [
        Space.org_id == org_id,
        Space.site_id == site_id,
        Space.status == "published",
        Space.published_at.is_not(None),
        Space.published_at <= moment,
        Space.deleted_at.is_(None),
    ]


def count_spaces(session: Session, conditions: list) -> int:
    stmt = select(func.count()).select_from(Space).where(*conditions)
    return int(session.scalar(stmt) or 0)


def fetch_space_page(
    session: Session,
    conditions: list,
    *,
    page: int,
    page_size: int,
) -> list[Space]:
    stmt: Select = (
        select(Space)
        .where(*conditions)
        .order_by(Space.sort_order.asc(), Space.slug.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(session.scalars(stmt))


def fetch_images_for_spaces(session: Session, space_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[SpaceImage]]:
    """一次取回整页图片，避免每个空间查一次（N+1）。"""

    if not space_ids:
        return {}
    stmt = (
        select(SpaceImage)
        .where(SpaceImage.space_id.in_(space_ids))
        .order_by(SpaceImage.sort_order.asc(), SpaceImage.id.asc())
    )
    grouped: dict[uuid.UUID, list[SpaceImage]] = {}
    for image in session.scalars(stmt):
        grouped.setdefault(image.space_id, []).append(image)
    return grouped


def fetch_facility_codes(session: Session, space_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[str]]:
    if not space_ids:
        return {}
    stmt = (
        select(SpaceFacility.space_id, SpaceFacility.facility_code)
        .where(SpaceFacility.space_id.in_(space_ids))
        .order_by(SpaceFacility.space_id.asc(), SpaceFacility.sort_order.asc(), SpaceFacility.facility_code.asc())
    )
    grouped: dict[uuid.UUID, list[str]] = {}
    for space_id, code in session.execute(stmt):
        grouped.setdefault(space_id, []).append(code)
    return grouped


def fetch_space_by_slug(
    session: Session, conditions: list, slug: str
) -> Space | None:
    stmt = select(Space).where(*conditions, Space.slug == slug).limit(1)
    return session.scalars(stmt).first()


def fetch_images_for_space(session: Session, space_id: uuid.UUID) -> list[SpaceImage]:
    stmt = (
        select(SpaceImage)
        .where(SpaceImage.space_id == space_id)
        .order_by(SpaceImage.sort_order.asc(), SpaceImage.id.asc())
    )
    return list(session.scalars(stmt))


def fetch_facilities(session: Session, space_id: uuid.UUID) -> list[tuple[SpaceFacility, FacilityDict | None]]:
    """左联字典：字典缺失时仍返回 code，详情页不会因为漏录而 500。"""

    stmt = (
        select(SpaceFacility, FacilityDict)
        .outerjoin(FacilityDict, FacilityDict.code == SpaceFacility.facility_code)
        .where(SpaceFacility.space_id == space_id)
        .order_by(FacilityDict.sort_order.asc().nulls_last(), SpaceFacility.facility_code.asc())
    )
    return [(link, entry) for link, entry in session.execute(stmt).all()]


def _neighbor_stmt(conditions: list, space: Space, direction: str, limit: int) -> Select:
    """同类型、同租户、已发布，按 sort_order 取紧邻的一侧。"""

    base = [
        *conditions,
        Space.space_type == space.space_type,
        Space.id != space.id,
    ]
    if direction == "prev":
        corner = or_(
            Space.sort_order < space.sort_order,
            and_(Space.sort_order == space.sort_order, Space.slug < space.slug),
        )
        return (
            select(Space)
            .where(*base, corner)
            .order_by(Space.sort_order.desc(), Space.slug.desc())
            .limit(limit)
        )
    corner = or_(
        Space.sort_order > space.sort_order,
        and_(Space.sort_order == space.sort_order, Space.slug > space.slug),
    )
    return (
        select(Space)
        .where(*base, corner)
        .order_by(Space.sort_order.asc(), Space.slug.asc())
        .limit(limit)
    )


def fetch_neighbors(session: Session, conditions: list, space: Space, limit: int = 2) -> list[Space]:
    """前一个 + 后一个；某侧不足时用另一侧的次近补齐，始终最多 limit 个。"""

    previous = list(session.scalars(_neighbor_stmt(conditions, space, "prev", limit)))
    following = list(session.scalars(_neighbor_stmt(conditions, space, "next", limit)))

    picked: list[Space] = []
    if previous:
        picked.append(previous[0])
    if following:
        picked.append(following[0])
    for candidate in previous[1:] + following[1:]:
        if len(picked) >= limit:
            break
        picked.append(candidate)
    return picked[:limit]
