# 官网公开空间接口契约

所有响应 `content-type: application/json; charset=utf-8`。时间字段本单不返回；金额字段不涉及。
接口只读、无鉴权；租户由网关请求头 `X-Org-Id` / `X-Site-Id` 注入，未传时用环境变量的默认值。

## `GET /api/site/spaces`

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `space_type` | query | 否 | string，可重复 | 取值为 `meeting_room` / `event_hall` / `training_room` / `private_office` / `lounge` / `studio`；支持逗号分隔；未知值 422 |
| `capacity` | query | 否 | integer ≥ 0 | 至少要容纳的人数，过滤 `capacity_max >= capacity` |
| `page` | query | 否 | integer ≥ 1，默认 1 | 页码 |
| `page_size` | query | 否 | integer，默认 12 | 最大 50；> 50 按 50，< 1 按 1 |

响应 `200`：

```json
{
  "items": [
    {
      "slug": "meeting-blue",
      "name": "蓝湾会议室",
      "space_type": "meeting_room",
      "capacity_min": 6,
      "capacity_max": 12,
      "summary": "12 人会议室，视频会议与投屏齐全。",
      "cover": {
        "url": "https://cdn.example.test/spaces/meeting-blue/meeting-blue-2.jpg",
        "width": 1600,
        "height": 900
      },
      "facility_codes": ["wifi", "projector", "video_conf", "whiteboard", "air_con", "coffee"]
    }
  ],
  "page": 1,
  "page_size": 12,
  "total": 67,
  "total_pages": 6,
  "has_next": true
}
```

公开条件（列表/详情/推荐共用）：`status = published`、`published_at IS NOT NULL AND published_at <= now()`、
`deleted_at IS NULL`、`org_id` 与 `site_id` 命中当前租户。排序固定为 `sort_order ASC, slug ASC`。

`422` 示例（未知类型）：

```json
{
  "detail": {
    "code": "INVALID_SPACE_TYPE",
    "message": "space_type 只接受 meeting_room / event_hall / ...",
    "input": ["ballroom"]
  }
}
```

参数类型错误（如 `page=0`、`capacity=-1`）由 FastAPI 返回标准 422 校验结构。

## `GET /api/site/spaces/{slug}`

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `slug` | path | 是 | string，1–80 字符 | 空间对外标识 |

响应 `200`：

```json
{
  "slug": "meeting-blue",
  "name": "蓝湾会议室",
  "space_type": "meeting_room",
  "space_type_label": "会议室",
  "capacity_min": 6,
  "capacity_max": 12,
  "summary": "12 人会议室，视频会议与投屏齐全。",
  "detail": "12 人标准会议室，配投影、视频会议终端与无线麦克风；图集四张，按运营排序展示。",
  "cover": {"url": "...", "width": 1600, "height": 900},
  "gallery": [
    {"url": ".../meeting-blue-2.jpg", "width": 1600, "height": 900, "sort_order": 10, "alt": "meeting-blue 图 2"}
  ],
  "facilities": [
    {"code": "wifi", "name_zh": "无线网络", "name_en": "Wi-Fi", "category": "network", "icon": "wifi"}
  ],
  "recommendations": [
    {
      "slug": "meeting-amber",
      "name": "晨光会议室",
      "space_type": "meeting_room",
      "capacity_max": 8,
      "summary": "8 人小会议室，适合项目周会与一对一沟通。",
      "cover": {"url": "...", "width": 1600, "height": 900}
    }
  ]
}
```

- `gallery` 按 `sort_order` 升序，`sort_order` 相同则按 id 升序；`cover` 优先取 `is_cover=true`，
  否则取顺序第一张，没有图时为 `null`。
- `facilities` 按设施字典的 `sort_order` 排序；字典缺该 code 时 `name_zh` 回退为 code、`category=unknown`。
- `recommendations` 为同类型按 `(sort_order, slug)` 前后相邻的空间，最多 2 个；该类型只有自己时为空数组。

`404`：

```json
{"detail": {"code": "SPACE_NOT_FOUND", "message": "空间不存在或未发布", "slug": "draft-space"}}
```

以下情况全部返回同一个 404（对外不可区分）：slug 不存在、`status` 非 `published`、`published_at` 在未来、
`deleted_at` 非空、`org_id` / `site_id` 与当前租户不符。

## `GET /healthz`

`{"status": "ok"}`；内部执行 `SELECT 1`，数据库不可用时返回 500。

## 复跑示例

```bash
curl -s "http://127.0.0.1:8046/api/site/spaces?space_type=meeting_room&capacity=10&page_size=50" | python -m json.tool
curl -s -o /dev/null -w '%{http_code}\n' "http://127.0.0.1:8046/api/site/spaces/draft-space"   # 404
curl -s "http://127.0.0.1:8046/api/site/spaces/meeting-blue" | python -m json.tool
```
