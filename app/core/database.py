from __future__ import annotations

from collections.abc import AsyncGenerator
from functools import wraps
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

_settings = get_settings()

# QueuePool 기본에 맞춘 명시값 (async 엔진은 내부적으로 동일 개념의 풀 사용).
# pool_recycle: 유휴 연결이 DB/프록시 idle 타임아웃 전에 교체되도록(초 단위).
_POOL_SIZE = 5
_MAX_OVERFLOW = 10
_POOL_TIMEOUT = 30
_POOL_RECYCLE = 1800

engine = create_async_engine(
    str(_settings.database_url),
    echo=_settings.sqlalchemy_echo,
    pool_pre_ping=True,
    pool_size=_POOL_SIZE,
    max_overflow=_MAX_OVERFLOW,
    pool_timeout=_POOL_TIMEOUT,
    pool_recycle=_POOL_RECYCLE,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


def transactional(fn: Any) -> Any:
    """session= 이 제공되면 그대로 전달하고, 없으면 새 AsyncSession을 자동 주입한다.

    Usage::

        @transactional
        async def my_query(query: str, *, session: AsyncSession) -> list[...]:
            return (await session.execute(...)).all()

        # session 없이 호출 → 데코레이터가 자동 생성
        await my_query("hello")

        # 기존 session 공유 → 같은 트랜잭션에서 실행
        await my_query("hello", session=existing_session)
    """
    @wraps(fn)
    async def wrapper(*args: Any, session: AsyncSession | None = None, **kwargs: Any) -> Any:
        if session is not None:
            return await fn(*args, session=session, **kwargs)
        async with AsyncSessionLocal() as _session:
            return await fn(*args, session=_session, **kwargs)
    return wrapper
