"""SQLAlchemy 2 引擎与会话。

迁移脚本和测试都复用这里的 metadata，保证「迁移出来的表」与「ORM 看到的表」是同一份定义。
"""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """所有业务表的基类。"""


def build_engine(database_url: str) -> Engine:
    """公开只读接口用的小连接池；连接失效自动重连。"""

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_timeout=5,
        future=True,
    )


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """脚本里用的短事务。"""

    session = factory()
    try:
        yield session
    finally:
        session.close()
