"""设施中文字典（数据迁移 0002 的种子来源，也是缺字典时的展示兜底说明）。

code 用小写下划线，一次录入后前端/小程序共用；中文名只在这里维护，
空间表只存 code，避免同一设施在不同空间里叫法不一致。
"""

from __future__ import annotations

from typing import NamedTuple


class FacilityEntry(NamedTuple):
    code: str
    name_zh: str
    name_en: str
    category: str
    icon: str
    sort_order: int


FACILITIES: tuple[FacilityEntry, ...] = (
    FacilityEntry("wifi", "无线网络", "Wi-Fi", "network", "wifi", 10),
    FacilityEntry("wired_net", "有线网络", "Wired network", "network", "ethernet", 20),
    FacilityEntry("projector", "投影仪", "Projector", "av", "projector", 30),
    FacilityEntry("led_screen", "LED 大屏", "LED screen", "av", "screen", 40),
    FacilityEntry("video_conf", "视频会议", "Video conferencing", "av", "video", 50),
    FacilityEntry("sound_system", "音响系统", "Sound system", "av", "speaker", 60),
    FacilityEntry("microphone", "无线麦克风", "Wireless microphone", "av", "microphone", 70),
    FacilityEntry("stage", "舞台", "Stage", "av", "stage", 80),
    FacilityEntry("lighting", "可调灯光", "Adjustable lighting", "av", "light", 90),
    FacilityEntry("podium", "讲台", "Podium", "furniture", "podium", 100),
    FacilityEntry("whiteboard", "白板", "Whiteboard", "furniture", "whiteboard", 110),
    FacilityEntry("flipchart", "翻页纸板", "Flip chart", "furniture", "flipchart", 120),
    FacilityEntry("movable_tables", "可移动桌椅", "Movable tables", "furniture", "table", 130),
    FacilityEntry("breakout_room", "分组讨论室", "Breakout room", "layout", "rooms", 140),
    FacilityEntry("lounge_area", "休息区", "Lounge area", "layout", "sofa", 150),
    FacilityEntry("storage", "储物间", "Storage", "layout", "box", 160),
    FacilityEntry("reception", "前台接待", "Reception", "service", "reception", 170),
    FacilityEntry("cloakroom", "衣帽寄存", "Cloakroom", "service", "hanger", 180),
    FacilityEntry("catering", "餐饮服务", "Catering", "service", "catering", 190),
    FacilityEntry("coffee", "咖啡机", "Coffee machine", "service", "coffee", 200),
    FacilityEntry("kitchen", "茶水间", "Pantry", "service", "kitchen", 210),
    FacilityEntry("printer", "打印复印", "Printing", "service", "printer", 220),
    FacilityEntry("phone_booth", "电话间", "Phone booth", "service", "phone", 230),
    FacilityEntry("air_con", "中央空调", "Air conditioning", "building", "aircon", 240),
    FacilityEntry("natural_light", "自然采光", "Natural light", "building", "sun", 250),
    FacilityEntry("elevator", "电梯直达", "Elevator access", "building", "elevator", 260),
    FacilityEntry("accessible", "无障碍通道", "Accessible access", "building", "accessible", 270),
    FacilityEntry("parking", "停车位", "Parking", "building", "parking", 280),
    FacilityEntry("security", "24 小时安保", "24h security", "building", "shield", 290),
)

FACILITY_CODES: frozenset[str] = frozenset(entry.code for entry in FACILITIES)
