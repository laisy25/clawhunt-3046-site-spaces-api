"""响应模型：字段名即对外契约，改字段要同步 docs/openapi.json 与 README。"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Cover(BaseModel):
    """列表封面。宽高由后台录入，前端据此占位，避免图片加载时页面跳动。"""

    url: str = Field(..., description="封面图 URL")
    width: int = Field(..., ge=0, description="原始宽度（px）")
    height: int = Field(..., ge=0, description="原始高度（px）")


class SpaceListItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str
    name: str
    space_type: str
    capacity_min: int
    capacity_max: int
    summary: str
    cover: Cover | None = None
    facility_codes: list[str] = Field(default_factory=list)


class SpacePage(BaseModel):
    items: list[SpaceListItem]
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1)
    total: int = Field(..., ge=0)
    total_pages: int = Field(..., ge=0)
    has_next: bool


class GalleryItem(BaseModel):
    url: str
    width: int
    height: int
    sort_order: int
    alt: str = ""


class FacilityItem(BaseModel):
    code: str
    name_zh: str = Field(..., description="设施中文名，来自后端设施字典")
    name_en: str = ""
    category: str = "general"
    icon: str = ""


class Recommendation(BaseModel):
    """同类型的相邻空间，按 sort_order 取前后各一个（不足时向另一侧补齐）。"""

    slug: str
    name: str
    space_type: str
    capacity_max: int
    summary: str
    cover: Cover | None = None


class SpaceDetail(BaseModel):
    slug: str
    name: str
    space_type: str
    space_type_label: str
    capacity_min: int
    capacity_max: int
    summary: str
    detail: str
    cover: Cover | None = None
    gallery: list[GalleryItem] = Field(default_factory=list)
    facilities: list[FacilityItem] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)


class ErrorBody(BaseModel):
    """错误体统一为 {detail: {code, ...}}，便于前端按 code 做兜底文案。"""

    detail: dict
