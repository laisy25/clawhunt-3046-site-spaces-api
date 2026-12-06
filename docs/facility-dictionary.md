# 设施字典（29 个 code）

来源：`app/facility_dict.py`；由 `python scripts/export_facility_dict.py` 生成，勿手改。
数据库表 `facility_dict` 由 Alembic 迁移 `0002_facility_dict` 从同一份定义写入，详情接口左联该表取中文名；
字典缺某个 code 时接口把 `name_zh` 退回 code 本身（`category=unknown`），不会 500。

| code | 中文名 | 英文名 | 分类 | 图标 | 排序 |
| --- | --- | --- | --- | --- | --- |

| `wifi` | 无线网络 | Wi-Fi | network | `wifi` | 10 |
| `wired_net` | 有线网络 | Wired network | network | `ethernet` | 20 |
| `projector` | 投影仪 | Projector | av | `projector` | 30 |
| `led_screen` | LED 大屏 | LED screen | av | `screen` | 40 |
| `video_conf` | 视频会议 | Video conferencing | av | `video` | 50 |
| `sound_system` | 音响系统 | Sound system | av | `speaker` | 60 |
| `microphone` | 无线麦克风 | Wireless microphone | av | `microphone` | 70 |
| `stage` | 舞台 | Stage | av | `stage` | 80 |
| `lighting` | 可调灯光 | Adjustable lighting | av | `light` | 90 |
| `podium` | 讲台 | Podium | furniture | `podium` | 100 |
| `whiteboard` | 白板 | Whiteboard | furniture | `whiteboard` | 110 |
| `flipchart` | 翻页纸板 | Flip chart | furniture | `flipchart` | 120 |
| `movable_tables` | 可移动桌椅 | Movable tables | furniture | `table` | 130 |
| `breakout_room` | 分组讨论室 | Breakout room | layout | `rooms` | 140 |
| `lounge_area` | 休息区 | Lounge area | layout | `sofa` | 150 |
| `storage` | 储物间 | Storage | layout | `box` | 160 |
| `reception` | 前台接待 | Reception | service | `reception` | 170 |
| `cloakroom` | 衣帽寄存 | Cloakroom | service | `hanger` | 180 |
| `catering` | 餐饮服务 | Catering | service | `catering` | 190 |
| `coffee` | 咖啡机 | Coffee machine | service | `coffee` | 200 |
| `kitchen` | 茶水间 | Pantry | service | `kitchen` | 210 |
| `printer` | 打印复印 | Printing | service | `printer` | 220 |
| `phone_booth` | 电话间 | Phone booth | service | `phone` | 230 |
| `air_con` | 中央空调 | Air conditioning | building | `aircon` | 240 |
| `natural_light` | 自然采光 | Natural light | building | `sun` | 250 |
| `elevator` | 电梯直达 | Elevator access | building | `elevator` | 260 |
| `accessible` | 无障碍通道 | Accessible access | building | `accessible` | 270 |
| `parking` | 停车位 | Parking | building | `parking` | 280 |
| `security` | 24 小时安保 | 24h security | building | `shield` | 290 |
