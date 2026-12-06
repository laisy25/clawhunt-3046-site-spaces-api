"""pytest 公共装置：真 PostgreSQL 16 + Alembic 迁移 + 每个用例重置数据。

连接串只从 TEST_DATABASE_URL / DATABASE_URL 读取，仓库里不写死口令。
测试库不存在时会自动 CREATE DATABASE，但不会碰生产库：务必指向专用库。
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from scripts import seed as seed_module  # noqa: E402
from scripts.seed import ORG_A, ORG_B, SITE_A, SITE_B  # noqa: E402

pytest_plugins: list[str] = []


def database_url() -> str:
    url = (os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL") or "").strip()
    if not url:
        pytest.fail(
            "需要 TEST_DATABASE_URL 或 DATABASE_URL 指向可写 PostgreSQL 16，"
            "例如 postgresql+psycopg://postgres@127.0.0.1:55436/clawhunt3046_test",
            pytrace=False,
        )
    return url


def ensure_database(url: str) -> None:
    target = make_url(url)
    if not target.database:
        raise RuntimeError("连接串必须带数据库名")
    admin_url = target.set(database="postgres")
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT", future=True)
    try:
        with admin.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": target.database},
            ).scalar()
            if not exists:
                connection.execute(text(f'CREATE DATABASE "{target.database}"'))
    finally:
        admin.dispose()


def reset_schema_and_migrate(url: str) -> None:
    """空 schema + alembic upgrade head：验证迁移本身能把库建起来。"""

    engine = create_engine(url, future=True)
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            connection.execute(text("CREATE SCHEMA public"))
    finally:
        engine.dispose()

    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")


@dataclass(frozen=True)
class PgEnv:
    url: str
    engine: object
    factory: sessionmaker[Session]
    app: object
    client: TestClient


@pytest.fixture(scope="session")
def pg() -> Iterator[PgEnv]:
    url = database_url()
    ensure_database(url)
    reset_schema_and_migrate(url)

    engine = create_engine(url, pool_pre_ping=True, future=True)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    settings = Settings(
        database_url=url,
        default_org_id=ORG_A,
        default_site_id=SITE_A,
    )
    application = create_app(settings)
    with TestClient(application) as client:
        yield PgEnv(url=url, engine=engine, factory=factory, app=application, client=client)
    engine.dispose()


@pytest.fixture()
def seeded(pg: PgEnv) -> Iterator[PgEnv]:
    """每个用例从同一份数据集起步，互不干扰。"""

    with pg.factory() as session:
        seed_module.truncate(session)
        seed_module.seed(session, now=datetime.now(timezone.utc))
        session.commit()
    yield pg


@pytest.fixture()
def client(seeded: PgEnv) -> TestClient:
    return seeded.client


@pytest.fixture()
def db(seeded: PgEnv) -> Iterator[Session]:
    with seeded.factory() as session:
        yield session


@pytest.fixture()
def dataset() -> list[seed_module.SpaceSeed]:
    return seed_module.build_dataset()


@pytest.fixture()
def expected() -> SimpleNamespace:
    """便捷常量，测试里避免重复硬编码。"""

    return SimpleNamespace(
        org_a=ORG_A,
        org_b=ORG_B,
        site_a=SITE_A,
        site_b=SITE_B,
    )
