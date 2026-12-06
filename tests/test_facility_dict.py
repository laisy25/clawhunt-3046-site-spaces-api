"""设施字典：迁移种子、唯一性、与空间关联的一致性。"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import func, select

from app.facility_dict import FACILITIES, FACILITY_CODES
from app.models import FacilityDict
from scripts.seed import build_dataset

ROOT = Path(__file__).resolve().parents[1]


def test_migration_seeds_full_facility_dictionary(db):
    count = db.scalar(select(func.count()).select_from(FacilityDict))
    assert count == len(FACILITIES) == 29
    codes = set(db.scalars(select(FacilityDict.code)))
    assert codes == set(FACILITY_CODES)


def test_facility_dictionary_has_unique_chinese_names(db):
    rows = list(db.scalars(select(FacilityDict)))
    names = [row.name_zh for row in rows]
    assert len(names) == len(set(names))
    for row in rows:
        assert row.name_zh and row.name_zh != row.code
        assert row.code == row.code.lower()


def test_facility_codes_used_by_seed_exist_in_dictionary(db):
    dictionary = set(db.scalars(select(FacilityDict.code)))
    used = {code for item in build_dataset() for code in item.facilities}
    assert used - dictionary == {"sky_deck"}  # 唯一的「字典缺失」样本，用于兜底测试


def test_facility_dictionary_covers_common_space_needs(db):
    """会议室高频设施必须都有中文名，避免详情页露出 code。"""

    rows = {row.code: row for row in db.scalars(select(FacilityDict))}
    for code in ["wifi", "projector", "whiteboard", "video_conf", "air_con"]:
        assert rows[code].name_zh
    categories = {row.category for row in rows.values()}
    assert {"network", "av", "furniture", "service", "building"} <= categories


def test_committed_dictionary_doc_lists_every_code():
    """docs/facility-dictionary.md 由脚本生成，逐条校验 29 个 code 都在，防止文档落后于字典。"""

    text = (ROOT / "docs" / "facility-dictionary.md").read_text(encoding="utf-8")
    for entry in FACILITIES:
        assert f"| `{entry.code}` | {entry.name_zh} |" in text
    rows = [line for line in text.splitlines() if line.startswith("| `")]
    assert len(rows) == len(FACILITIES) == 29
