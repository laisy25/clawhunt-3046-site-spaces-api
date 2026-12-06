"""应用工厂。

用 ``uvicorn app.main:create_app --factory`` 启动：DATABASE_URL 缺失时在启动阶段就失败，
而不是等到第一个请求才 500。测试也走同一个工厂，只换 settings。
"""

from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy import text

from .api import router
from .config import Settings, load_settings
from .db import build_engine, build_session_factory


DESCRIPTION = (
    "会员空间平台官网公开接口：空间列表与详情。只读、无鉴权，数据来自客户私有部署的 "
    "PostgreSQL 16；所有示例数据均为虚构。"
)


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or load_settings()
    engine = build_engine(resolved.database_url)
    session_factory = build_session_factory(engine)

    app = FastAPI(
        title="会员空间平台 · 官网公开空间接口",
        version="1.0.0",
        description=DESCRIPTION,
        openapi_tags=[
            {"name": "site-spaces", "description": "官网 / 小程序共用的空间目录接口"},
            {"name": "ops", "description": "探活"},
        ],
    )
    app.state.settings = resolved
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.include_router(router)

    @app.get("/healthz", tags=["ops"], summary="探活（含数据库连通性）")
    def healthz() -> dict:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app
