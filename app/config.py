"""运行配置：全部来自环境变量，仓库内不写死连接串与密钥。

本单只读公开接口，不持有任何写权限凭据；org/site 的默认值用于官网单站点部署，
接入网关后由网关注入的请求头覆盖（对接点见 README）。
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """缺少必需环境变量时抛出，避免带着空配置启动。"""


@dataclass(frozen=True)
class Settings:
    """应用设置快照。"""

    database_url: str
    default_org_id: uuid.UUID
    default_site_id: uuid.UUID
    page_size_default: int = 12
    page_size_max: int = 50


def _uuid_env(env: dict[str, str], key: str) -> uuid.UUID:
    raw = (env.get(key) or "").strip()
    if not raw:
        raise ConfigError(f"{key} 未设置：请注入本部署所属的租户标识")
    try:
        return uuid.UUID(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} 不是合法 UUID: {raw!r}") from exc


def load_settings(env: dict[str, str] | None = None) -> Settings:
    """从环境变量读取设置；缺 DATABASE_URL 时立即失败。"""

    source = dict(os.environ) if env is None else env
    database_url = (source.get("DATABASE_URL") or "").strip()
    if not database_url:
        raise ConfigError(
            "DATABASE_URL 未设置：请指向可读的 PostgreSQL 16 实例，"
            "例如 postgresql+psycopg://app@127.0.0.1:55436/clawhunt3046"
        )

    page_size_default = int(source.get("SITE_PAGE_SIZE_DEFAULT") or 12)
    page_size_max = int(source.get("SITE_PAGE_SIZE_MAX") or 50)
    if page_size_default < 1 or page_size_max < 1:
        raise ConfigError("SITE_PAGE_SIZE_DEFAULT / SITE_PAGE_SIZE_MAX 必须为正整数")
    if page_size_default > page_size_max:
        raise ConfigError("SITE_PAGE_SIZE_DEFAULT 不能大于 SITE_PAGE_SIZE_MAX")

    return Settings(
        database_url=database_url,
        default_org_id=_uuid_env(source, "SITE_DEFAULT_ORG_ID"),
        default_site_id=_uuid_env(source, "SITE_DEFAULT_SITE_ID"),
        page_size_default=page_size_default,
        page_size_max=page_size_max,
    )
