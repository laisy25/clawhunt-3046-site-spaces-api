"""虚构演示数据：测试与本地 demo 共用同一份数据集，避免「测试里一套、演示里另一套」。

数据全部虚构：空间名、图片域名（``cdn.example.test``）与描述均为占位内容，
不含客户名称、真实企业或个人信息。固定 UUID（uuid5）保证重复执行结果一致。
"""

from __future__ import annotations

import argparse
import os
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.facility_dict import FACILITY_CODES  # noqa: E402
from app.models import Space, SpaceFacility, SpaceImage  # noqa: E402

ORG_A = uuid.UUID("11111111-1111-1111-1111-111111111111")
ORG_B = uuid.UUID("22222222-2222-2222-2222-222222222222")
SITE_A = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
SITE_B = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")

NAMESPACE = uuid.UUID("30460000-0000-4000-8000-000000000000")

IMAGE_BASE = "https://cdn.example.test/spaces"


@dataclass
class ImageSeed:
    name: str
    width: int
    height: int
    sort_order: int
    is_cover: bool = False
    alt: str = ""


@dataclass
class SpaceSeed:
    slug: str
    name: str
    space_type: str
    capacity_min: int
    capacity_max: int
    summary: str
    detail: str
    sort_order: int
    status: str = "published"
    days_published_ago: int = 30
    deleted: bool = False
    org_id: uuid.UUID = ORG_A
    site_id: uuid.UUID = SITE_A
    images: list[ImageSeed] = field(default_factory=list)
    facilities: list[str] = field(default_factory=list)


def _images(prefix: str, specs: list[tuple[int, int, int, bool]]) -> list[ImageSeed]:
    return [
        ImageSeed(
            name=f"{prefix}-{index}.jpg",
            width=width,
            height=height,
            sort_order=sort_order,
            is_cover=is_cover,
            alt=f"{prefix} 图 {index}",
        )
        for index, (width, height, sort_order, is_cover) in enumerate(specs, start=1)
    ]


def build_dataset() -> list[SpaceSeed]:
    """15 个手工样本（含各类边界）+ 58 个批量样本，共 67 个已发布空间。"""

    spaces: list[SpaceSeed] = [
        SpaceSeed(
            slug="meeting-amber",
            name="晨光会议室",
            space_type="meeting_room",
            capacity_min=4,
            capacity_max=8,
            summary="8 人小会议室，适合项目周会与一对一沟通。",
            detail="独立隔音小会议室，靠窗，配 55 寸显示屏与白板；容纳 8 人，容量不足 10 人。",
            sort_order=10,
            images=_images("meeting-amber", [(1600, 900, 10, True)]),
            facilities=["wifi", "whiteboard", "air_con"],
        ),
        SpaceSeed(
            slug="meeting-blue",
            name="蓝湾会议室",
            space_type="meeting_room",
            capacity_min=6,
            capacity_max=12,
            summary="12 人会议室，视频会议与投屏齐全。",
            detail="12 人标准会议室，配投影、视频会议终端与无线麦克风；图集四张，按运营排序展示。",
            sort_order=20,
            images=_images(
                "meeting-blue",
                [
                    (1200, 800, 30, False),
                    (1600, 900, 10, True),
                    (1000, 1000, 40, False),
                    (1600, 1200, 20, False),
                ],
            ),
            facilities=["wifi", "projector", "video_conf", "whiteboard", "air_con", "coffee"],
        ),
        SpaceSeed(
            slug="meeting-coral",
            name="珊瑚会议室",
            space_type="meeting_room",
            capacity_min=10,
            capacity_max=20,
            summary="20 人中型会议室，带 LED 大屏。",
            detail="20 人中型会议室，LED 大屏与音响系统；可变 6 组讨论岛。",
            sort_order=30,
            images=_images("meeting-coral", [(1920, 1080, 10, True), (1200, 900, 20, False)]),
            facilities=["wifi", "led_screen", "sound_system", "movable_tables"],
        ),
        SpaceSeed(
            slug="meeting-dune",
            name="沙丘会议室",
            space_type="meeting_room",
            capacity_min=12,
            capacity_max=30,
            summary="30 人培训式会议室，暂未配图。",
            detail="30 人培训式会议室，可切换 U 型布局；图片尚未上传，列表封面为空。",
            sort_order=40,
            images=[],
            facilities=["wifi", "projector"],
        ),
        SpaceSeed(
            slug="hall-ember",
            name="余烬多功能厅",
            space_type="event_hall",
            capacity_min=40,
            capacity_max=80,
            summary="80 人路演厅，舞台与灯光齐全。",
            detail="80 人路演厅，含舞台、灯光与调音台，适合发布会与行业沙龙。",
            sort_order=50,
            images=_images("hall-ember", [(2400, 1350, 10, True)]),
            facilities=["wifi", "stage", "lighting", "sound_system", "microphone", "reception"],
        ),
        SpaceSeed(
            slug="lounge-frost",
            name="霜降洽谈区",
            space_type="lounge",
            capacity_min=2,
            capacity_max=6,
            summary="安静洽谈区，适合 2–6 人小聊。",
            detail="半开放洽谈区，配沙发与咖啡机，适合会员面谈。",
            sort_order=60,
            images=_images("lounge-frost", [(1600, 900, 10, True)]),
            facilities=["wifi", "coffee", "lounge_area"],
        ),
        SpaceSeed(
            slug="studio-glade",
            name="林间录制间",
            space_type="studio",
            capacity_min=1,
            capacity_max=4,
            summary="播客与短视频录制间。",
            detail="4 人以内录制间，含吸音墙、提词器与补光灯。",
            sort_order=70,
            images=_images("studio-glade", [(1080, 1080, 10, True)]),
            facilities=["wifi", "microphone", "lighting"],
        ),
        SpaceSeed(
            slug="draft-space",
            name="未发布草稿空间",
            space_type="meeting_room",
            capacity_min=4,
            capacity_max=10,
            summary="草稿状态，官网不可见。",
            detail="运营编辑中的草稿，不应出现在任何公开接口里。",
            sort_order=80,
            status="draft",
            days_published_ago=0,
            images=_images("draft-space", [(800, 600, 10, True)]),
        ),
        SpaceSeed(
            slug="archived-space",
            name="已归档空间",
            space_type="event_hall",
            capacity_min=20,
            capacity_max=40,
            summary="已归档，官网不可见。",
            detail="历史空间，状态为 archived，公开接口必须 404。",
            sort_order=90,
            status="archived",
            images=_images("archived-space", [(800, 600, 10, True)]),
        ),
        SpaceSeed(
            slug="scheduled-space",
            name="排期未到空间",
            space_type="training_room",
            capacity_min=8,
            capacity_max=16,
            summary="状态已发布但上线时间在未来。",
            detail="定时上线样本：status=published，published_at 在未来，公开接口不应返回。",
            sort_order=100,
            days_published_ago=-7,
            images=_images("scheduled-space", [(800, 600, 10, True)]),
        ),
        SpaceSeed(
            slug="deleted-space",
            name="已删除空间",
            space_type="lounge",
            capacity_min=2,
            capacity_max=6,
            summary="已软删除。",
            detail="soft delete 样本：deleted_at 有值，列表与详情都必须过滤。",
            sort_order=110,
            deleted=True,
            images=_images("deleted-space", [(800, 600, 10, True)]),
        ),
        SpaceSeed(
            slug="other-org-space",
            name="他租户空间",
            space_type="meeting_room",
            capacity_min=8,
            capacity_max=20,
            summary="属于另一个 org 的空间。",
            detail="租户隔离样本：org_id 不同，默认租户的公开接口不应返回。",
            sort_order=120,
            org_id=ORG_B,
            images=_images("other-org-space", [(800, 600, 10, True)]),
        ),
        SpaceSeed(
            slug="other-site-space",
            name="他站点空间",
            space_type="meeting_room",
            capacity_min=8,
            capacity_max=20,
            summary="属于同租户另一个站点。",
            detail="站点隔离样本：site_id 不同，默认站点的公开接口不应返回。",
            sort_order=130,
            site_id=SITE_B,
            images=_images("other-site-space", [(800, 600, 10, True)]),
        ),
        SpaceSeed(
            slug="mixed-facility-space",
            name="混装设施空间",
            space_type="meeting_room",
            capacity_min=5,
            capacity_max=15,
            summary="含字典里没有的设施码，用于验证兜底。",
            detail="设施含 sky_deck（字典未收录）与 wifi（字典已收录），详情接口需给出 code 兜底。",
            sort_order=140,
            images=_images("mixed-facility-space", [(1200, 800, 10, True)]),
            facilities=["sky_deck", "wifi"],
        ),
        SpaceSeed(
            slug="office-isle",
            name="孤岛独立办公室",
            space_type="private_office",
            capacity_min=1,
            capacity_max=6,
            summary="该类型下唯一已发布空间。",
            detail="private_office 类型只有一个已发布空间，详情页相邻推荐为空数组。",
            sort_order=150,
            images=_images("office-isle", [(1200, 800, 10, True)]),
            facilities=["wifi", "phone_booth"],
        ),
    ]

    types = ["meeting_room", "event_hall", "training_room", "lounge", "studio"]
    codes = sorted(FACILITY_CODES)
    for index in range(1, 59):
        space_type = types[index % len(types)]
        capacity_min = (index % 5) * 2
        capacity_max = max(capacity_min + 2, 6 + (index % 13))
        if space_type == "meeting_room" and index % 20 == 0:
            # 故意留两个「上限 8 人」的会议室，用来验证 capacity=10 的排除逻辑。
            capacity_max = 8
        images: list[ImageSeed] = []
        if index % 7 != 0:
            images.append(ImageSeed(f"gen-{index:03d}-1.jpg", 1600, 900, 10, True, f"批量样本 {index} 封面"))
        if index % 11 == 0:
            images.append(ImageSeed(f"gen-{index:03d}-2.jpg", 1200, 800, 20, False, f"批量样本 {index} 图 2"))
        spaces.append(
            SpaceSeed(
                slug=f"gen-{index:03d}",
                name=f"批量空间 {index:03d}",
                space_type=space_type,
                capacity_min=capacity_min,
                capacity_max=capacity_max,
                summary=f"批量样本 {index:03d}，用于分页与筛选回归。",
                detail=f"批量样本 {index:03d} 的详情占位文本，类型 {space_type}，容纳 {capacity_min}–{capacity_max} 人。",
                sort_order=1000 + index,
                images=images,
                # 两个索引偶尔撞到同一个 code，去重后写入（uq_space_facility_code 会拦住重复）。
                facilities=list(
                    dict.fromkeys([codes[(index * 3) % len(codes)], codes[(index * 7 + 5) % len(codes)]])
                ),
            )
        )
    return spaces


def _image_url(slug: str, name: str) -> str:
    return f"{IMAGE_BASE}/{slug}/{name}"


def space_id(slug: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"space:{slug}")


def seed(session: Session, dataset: list[SpaceSeed] | None = None, now: datetime | None = None) -> dict[str, int]:
    """写入数据集；调用方负责先清空（见 :func:`truncate`）。"""

    moment = now or datetime.now(timezone.utc)
    rows = dataset if dataset is not None else build_dataset()
    counts = {"spaces": 0, "images": 0, "facilities": 0}

    for item in rows:
        space_uuid = space_id(item.slug)
        published_at = None
        if item.status != "draft":
            published_at = moment - timedelta(days=item.days_published_ago)
        session.add(
            Space(
                id=space_uuid,
                org_id=item.org_id,
                site_id=item.site_id,
                slug=item.slug,
                name=item.name,
                space_type=item.space_type,
                capacity_min=item.capacity_min,
                capacity_max=item.capacity_max,
                summary=item.summary,
                detail=item.detail,
                status=item.status,
                published_at=published_at,
                sort_order=item.sort_order,
                created_by="seed",
                deleted_at=moment if item.deleted else None,
            )
        )
        counts["spaces"] += 1

        for image in item.images:
            url = _image_url(item.slug, image.name)
            session.add(
                SpaceImage(
                    id=uuid.uuid5(NAMESPACE, f"image:{url}"),
                    org_id=item.org_id,
                    site_id=item.site_id,
                    space_id=space_uuid,
                    url=url,
                    width=image.width,
                    height=image.height,
                    alt=image.alt,
                    sort_order=image.sort_order,
                    is_cover=image.is_cover,
                    created_by="seed",
                )
            )
            counts["images"] += 1

        for order, code in enumerate(item.facilities, start=1):
            session.add(
                SpaceFacility(
                    id=uuid.uuid5(NAMESPACE, f"facility:{item.slug}:{code}"),
                    org_id=item.org_id,
                    site_id=item.site_id,
                    space_id=space_uuid,
                    facility_code=code,
                    sort_order=order * 10,
                    created_by="seed",
                )
            )
            counts["facilities"] += 1

    session.flush()
    return counts


def truncate(session: Session) -> None:
    """清空业务数据；设施字典由迁移维护，不在这里删。"""

    session.execute(
        text("TRUNCATE TABLE space_facility, space_image, space RESTART IDENTITY CASCADE")
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="写入虚构演示数据")
    parser.add_argument("--reset", action="store_true", help="先清空 space / space_image / space_facility")
    args = parser.parse_args()

    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL 未设置")
    engine = create_engine(url, future=True)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        if args.reset:
            truncate(session)
        counts = seed(session)
        session.commit()
    engine.dispose()
    print("seeded:", counts)


if __name__ == "__main__":
    main()
