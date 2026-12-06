# 会员空间平台 · 官网公开空间接口 v1.0.0

会员空间平台官网公开接口：空间列表与详情。只读、无鉴权，数据来自客户私有部署的 PostgreSQL 16；所有示例数据均为虚构。

> 本文件由 `python scripts/export_openapi.py` 从应用生成，勿手改。

## 端点总览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/site/spaces` | 空间列表（公开） |
| `GET` | `/api/site/spaces/{slug}` | 空间详情（公开） |
| `GET` | `/healthz` | 探活（含数据库连通性） |

## `GET /api/site/spaces`

**空间列表（公开）**

只返回已发布且未删除的空间。space_type 可多选（重复参数或逗号分隔）；capacity 表示「至少要容纳多少人」，按空间上限 capacity_max >= capacity 过滤；page 从 1 开始；page_size 默认 12，超过 50 按 50 处理。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `space_type` | query | 否 | array<string> \| null | 空间类型，可重复传或逗号分隔：meeting_room / event_hall / training_room / private_office / lounge / studio |
| `capacity` | query | 否 | integer \| null | 至少要容纳的人数 |
| `page` | query | 否 | integer | 页码，从 1 开始 |
| `page_size` | query | 否 | integer \| null | 每页条数，默认 12，最大 50（超出按 50 处理） |

| 状态码 | 内容 |
| --- | --- |
| 200 | 分页后的空间列表 |
| 422 | 参数不合法（未知 space_type、容量或页码越界） |

## `GET /api/site/spaces/{slug}`

**空间详情（公开）**

返回详情、按 sort_order 排序的图集、带中文名的设施列表，以及同类型的前后各一个相邻空间。slug 不存在、未发布、已归档、已软删除或不属于当前站点，一律 404。

| 参数 | 位置 | 必填 | 类型 | 说明 |
| --- | --- | --- | --- | --- |
| `slug` | path | 是 | string | 空间 slug |

| 状态码 | 内容 |
| --- | --- |
| 200 | 空间详情 |
| 404 | slug 不存在或空间不可公开 |
| 422 | Validation Error |

## `GET /healthz`

**探活（含数据库连通性）**

| 状态码 | 内容 |
| --- | --- |
| 200 | Successful Response |

## 数据结构

### Cover

列表封面。宽高由后台录入，前端据此占位，避免图片加载时页面跳动。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `url` | string | 是 | 封面图 URL |
| `width` | integer | 是 | 原始宽度（px） |
| `height` | integer | 是 | 原始高度（px） |

### ErrorBody

错误体统一为 {detail: {code, ...}}，便于前端按 code 做兜底文案。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `detail` | object | 是 |  |

### FacilityItem

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `code` | string | 是 |  |
| `name_zh` | string | 是 | 设施中文名，来自后端设施字典 |
| `name_en` | string | 否 |  |
| `category` | string | 否 |  |
| `icon` | string | 否 |  |

### GalleryItem

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `url` | string | 是 |  |
| `width` | integer | 是 |  |
| `height` | integer | 是 |  |
| `sort_order` | integer | 是 |  |
| `alt` | string | 否 |  |

### HTTPValidationError

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `detail` | array<`ValidationError`> | 否 |  |

### Recommendation

同类型的相邻空间，按 sort_order 取前后各一个（不足时向另一侧补齐）。

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `slug` | string | 是 |  |
| `name` | string | 是 |  |
| `space_type` | string | 是 |  |
| `capacity_max` | integer | 是 |  |
| `summary` | string | 是 |  |
| `cover` | `Cover` \| null | 否 |  |

### SpaceDetail

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `slug` | string | 是 |  |
| `name` | string | 是 |  |
| `space_type` | string | 是 |  |
| `space_type_label` | string | 是 |  |
| `capacity_min` | integer | 是 |  |
| `capacity_max` | integer | 是 |  |
| `summary` | string | 是 |  |
| `detail` | string | 是 |  |
| `cover` | `Cover` \| null | 否 |  |
| `gallery` | array<`GalleryItem`> | 否 |  |
| `facilities` | array<`FacilityItem`> | 否 |  |
| `recommendations` | array<`Recommendation`> | 否 |  |

### SpaceListItem

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `slug` | string | 是 |  |
| `name` | string | 是 |  |
| `space_type` | string | 是 |  |
| `capacity_min` | integer | 是 |  |
| `capacity_max` | integer | 是 |  |
| `summary` | string | 是 |  |
| `cover` | `Cover` \| null | 否 |  |
| `facility_codes` | array<string> | 否 |  |

### SpacePage

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `items` | array<`SpaceListItem`> | 是 |  |
| `page` | integer | 是 |  |
| `page_size` | integer | 是 |  |
| `total` | integer | 是 |  |
| `total_pages` | integer | 是 |  |
| `has_next` | boolean | 是 |  |

### ValidationError

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `loc` | array<string \| integer> | 是 |  |
| `msg` | string | 是 |  |
| `type` | string | 是 |  |
| `input` | object | 否 |  |
| `ctx` | object | 否 |  |
