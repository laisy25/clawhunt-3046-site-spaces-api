"""空间类型与发布状态。

类型是后端契约的一部分：官网/小程序按 code 分组渲染，中文标签只用于展示，
所以 code 用小写下划线，标签集中在 SPACE_TYPE_LABELS，避免前端各写一份。
"""

from __future__ import annotations

from enum import StrEnum


class SpaceType(StrEnum):
    MEETING_ROOM = "meeting_room"
    EVENT_HALL = "event_hall"
    TRAINING_ROOM = "training_room"
    PRIVATE_OFFICE = "private_office"
    LOUNGE = "lounge"
    STUDIO = "studio"


SPACE_TYPE_LABELS: dict[str, str] = {
    SpaceType.MEETING_ROOM: "会议室",
    SpaceType.EVENT_HALL: "多功能厅",
    SpaceType.TRAINING_ROOM: "培训室",
    SpaceType.PRIVATE_OFFICE: "独立办公室",
    SpaceType.LOUNGE: "休闲洽谈区",
    SpaceType.STUDIO: "直播 / 录制间",
}


class SpaceStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


def parse_space_types(raw: list[str] | None) -> list[str]:
    """把重复参数和逗号写法统一成去重后的 code 列表。

    ``?space_type=meeting_room&space_type=event_hall`` 与
    ``?space_type=meeting_room,event_hall`` 等价；未知 code 由调用方拒绝（422），
    避免把拼错的类型静默当成「无筛选」而返回全量数据。
    """

    if not raw:
        return []
    seen: list[str] = []
    for chunk in raw:
        for item in str(chunk).split(","):
            code = item.strip().lower()
            if code and code not in seen:
                seen.append(code)
    return seen
