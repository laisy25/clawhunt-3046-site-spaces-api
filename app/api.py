"""官网公开路由：GET /api/site/spaces 与 GET /api/site/spaces/{slug}。

这里只做参数校验、租户解析和分页封顶，查询与装配在 repository / services。
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from sqlalchemy.orm import Session

from . import services
from .config import Settings
from .enums import SpaceType, parse_space_types
from .schemas import ErrorBody, SpaceDetail, SpacePage


router = APIRouter(prefix="/api/site", tags=["site-spaces"])


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_session(request: Request):
    factory = request.app.state.session_factory
    session: Session = factory()
    try:
        yield session
    finally:
        session.close()


def get_tenant(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> tuple[uuid.UUID, uuid.UUID]:
    """网关注入 X-Org-Id / X-Site-Id；单站点官网不传头时用环境变量里的默认值。"""

    raw_org = request.headers.get("x-org-id")
    raw_site = request.headers.get("x-site-id")
    try:
        org_id = uuid.UUID(raw_org) if raw_org else settings.default_org_id
        site_id = uuid.UUID(raw_site) if raw_site else settings.default_site_id
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_TENANT_HEADER", "message": "X-Org-Id / X-Site-Id 必须是 UUID"},
        ) from exc
    return org_id, site_id


def _invalid_space_type(values: list[str]) -> HTTPException:
    allowed = [member.value for member in SpaceType]
    return HTTPException(
        status_code=422,
        detail={
            "code": "INVALID_SPACE_TYPE",
            "message": "space_type 只接受 " + " / ".join(allowed),
            "input": values,
        },
    )


@router.get(
    "/spaces",
    response_model=SpacePage,
    summary="空间列表（公开）",
    description=(
        "只返回已发布且未删除的空间。space_type 可多选（重复参数或逗号分隔）；"
        "capacity 表示「至少要容纳多少人」，按空间上限 capacity_max >= capacity 过滤；"
        "page 从 1 开始；page_size 默认 12，超过 50 按 50 处理。"
    ),
    responses={
        200: {"description": "分页后的空间列表"},
        422: {"model": ErrorBody, "description": "参数不合法（未知 space_type、容量或页码越界）"},
    },
)
def list_spaces(
    space_type: list[str] | None = Query(
        default=None,
        description="空间类型，可重复传或逗号分隔：meeting_room / event_hall / training_room / private_office / lounge / studio",
    ),
    capacity: int | None = Query(default=None, ge=0, description="至少要容纳的人数"),
    page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
    page_size: int | None = Query(default=None, description="每页条数，默认 12，最大 50（超出按 50 处理）"),
    tenant: tuple[uuid.UUID, uuid.UUID] = Depends(get_tenant),
    settings: Settings = Depends(get_settings),
    session: Session = Depends(get_session),
) -> SpacePage:
    requested = parse_space_types(space_type)
    allowed = {member.value for member in SpaceType}
    unknown = [code for code in requested if code not in allowed]
    if unknown:
        raise _invalid_space_type(unknown)

    size = settings.page_size_default if page_size is None else page_size
    # 越界不报错而是收敛：官网翻页控件传大了不该 400/422，按最大 50 出数据。
    size = max(1, min(size, settings.page_size_max))

    org_id, site_id = tenant
    return services.list_page(
        session,
        org_id=org_id,
        site_id=site_id,
        space_types=requested,
        capacity=capacity,
        page=page,
        page_size=size,
    )


@router.get(
    "/spaces/{slug}",
    response_model=SpaceDetail,
    summary="空间详情（公开）",
    description=(
        "返回详情、按 sort_order 排序的图集、带中文名的设施列表，以及同类型的前后各一个相邻空间。"
        "slug 不存在、未发布、已归档、已软删除或不属于当前站点，一律 404。"
    ),
    responses={
        200: {"description": "空间详情"},
        404: {"model": ErrorBody, "description": "slug 不存在或空间不可公开"},
    },
)
def get_space(
    slug: str = Path(..., min_length=1, max_length=80, description="空间 slug"),
    tenant: tuple[uuid.UUID, uuid.UUID] = Depends(get_tenant),
    session: Session = Depends(get_session),
) -> SpaceDetail:
    org_id, site_id = tenant
    detail = services.space_detail(session, org_id=org_id, site_id=site_id, slug=slug)
    if detail is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "SPACE_NOT_FOUND", "message": "空间不存在或未发布", "slug": slug},
        )
    return detail
