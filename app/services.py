"""业务装配：把 ORM 行拼成对外响应，并把「容量」「封面」「相邻推荐」的口径写在一处。"""

from __future__ import annotations

import math
import uuid

from sqlalchemy.orm import Session

from . import repository
from .enums import SPACE_TYPE_LABELS
from .models import Space, SpaceImage
from .schemas import (
    Cover,
    FacilityItem,
    GalleryItem,
    Recommendation,
    SpaceDetail,
    SpaceListItem,
    SpacePage,
)


def pick_cover(images: list[SpaceImage]) -> SpaceImage | None:
    """封面优先取 is_cover；运营漏标时退化为排序最靠前的一张；没有图返回 None。"""

    if not images:
        return None
    flagged = [image for image in images if image.is_cover]
    if flagged:
        return flagged[0]
    return images[0]


def to_cover(image: SpaceImage | None) -> Cover | None:
    if image is None:
        return None
    return Cover(url=image.url, width=image.width, height=image.height)


def to_gallery_item(image: SpaceImage) -> GalleryItem:
    return GalleryItem(
        url=image.url,
        width=image.width,
        height=image.height,
        sort_order=image.sort_order,
        alt=image.alt or "",
    )


def to_recommendation(space: Space, cover: SpaceImage | None) -> Recommendation:
    return Recommendation(
        slug=space.slug,
        name=space.name,
        space_type=space.space_type,
        capacity_max=space.capacity_max,
        summary=space.summary,
        cover=to_cover(cover),
    )


def list_page(
    session: Session,
    *,
    org_id: uuid.UUID,
    site_id: uuid.UUID,
    space_types: list[str],
    capacity: int | None,
    page: int,
    page_size: int,
) -> SpacePage:
    conditions = repository.public_conditions(org_id, site_id)
    if space_types:
        conditions.append(Space.space_type.in_(space_types))
    # 容量口径：capacity 是「至少要坐得下多少人」，所以比的是空间上限 capacity_max。
    if capacity is not None:
        conditions.append(Space.capacity_max >= capacity)

    total = repository.count_spaces(session, conditions)
    rows = repository.fetch_space_page(session, conditions, page=page, page_size=page_size)
    ids = [row.id for row in rows]
    images = repository.fetch_images_for_spaces(session, ids)
    codes = repository.fetch_facility_codes(session, ids)

    items = [
        SpaceListItem(
            slug=row.slug,
            name=row.name,
            space_type=row.space_type,
            capacity_min=row.capacity_min,
            capacity_max=row.capacity_max,
            summary=row.summary,
            cover=to_cover(pick_cover(images.get(row.id, []))),
            facility_codes=codes.get(row.id, []),
        )
        for row in rows
    ]
    total_pages = math.ceil(total / page_size) if total else 0
    return SpacePage(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
        has_next=page < total_pages,
    )


def space_detail(
    session: Session,
    *,
    org_id: uuid.UUID,
    site_id: uuid.UUID,
    slug: str,
) -> SpaceDetail | None:
    """返回 None 表示「不存在或不可公开」，由路由层统一转 404（两种原因对外不可区分）。"""

    conditions = repository.public_conditions(org_id, site_id)
    space = repository.fetch_space_by_slug(session, conditions, slug)
    if space is None:
        return None

    images = repository.fetch_images_for_space(session, space.id)
    facilities = repository.fetch_facilities(session, space.id)
    neighbors = repository.fetch_neighbors(session, conditions, space)
    neighbor_covers = repository.fetch_images_for_spaces(session, [row.id for row in neighbors])

    return SpaceDetail(
        slug=space.slug,
        name=space.name,
        space_type=space.space_type,
        space_type_label=SPACE_TYPE_LABELS.get(space.space_type, space.space_type),
        capacity_min=space.capacity_min,
        capacity_max=space.capacity_max,
        summary=space.summary,
        detail=space.detail,
        cover=to_cover(pick_cover(images)),
        gallery=[to_gallery_item(image) for image in images],
        facilities=[
            FacilityItem(
                code=link.facility_code,
                # 字典缺该 code 时退回 code 本身，而不是 500 或空串。
                name_zh=entry.name_zh if entry is not None else link.facility_code,
                name_en=entry.name_en if entry is not None else "",
                category=entry.category if entry is not None else "unknown",
                icon=entry.icon if entry is not None else "",
            )
            for link, entry in facilities
        ],
        recommendations=[
            to_recommendation(row, pick_cover(neighbor_covers.get(row.id, []))) for row in neighbors
        ],
    )
