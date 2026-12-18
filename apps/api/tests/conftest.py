import dataclasses
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from alembic import command
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event, make_url, text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, InlineJobQueue, MemorySender
from app.core.config import CONTENT_DIR, Settings
from app.core.container import Container, build_container
from app.core.db import SET_TIMEOUTS
from app.core.deps import get_clock, get_jobs, get_sender
from app.main import create_app
from app.modules.content import service as content
from tests.support import ORIGIN, REMINDER_LINK_KEY, TEST_DATABASE_URL, alembic_config, public_tables, sign_in


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    database = make_url(TEST_DATABASE_URL).database or ""
    if not database.endswith("_test"):
        pytest.exit(f"refusing to run against {database!r}: TEST_DATABASE_URL must name a *_test database")
    engine = create_engine(TEST_DATABASE_URL)
    with engine.begin() as connection:
        for table in public_tables(engine):
            connection.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
    command.upgrade(alembic_config(TEST_DATABASE_URL), "head")
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        database_url=TEST_DATABASE_URL,
        app_origin=ORIGIN,
        reminder_link_key=REMINDER_LINK_KEY,
    )


@pytest.fixture(scope="session")
def container(engine: Engine, settings: Settings) -> Iterator[Container]:
    container = build_container(settings)
    yield container
    container.close()


@pytest.fixture(autouse=True)
def _clean_tables(engine: Engine) -> Iterator[None]:
    yield
    tables = [table for table in public_tables(engine) if table != "alembic_version"]
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {', '.join(tables)} CASCADE"))


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock()


@pytest.fixture
def sender() -> MemorySender:
    return MemorySender()


def make_app(container: Container, clock: FixedClock, sender: MemorySender) -> FastAPI:
    app = create_app(container=container)
    app.dependency_overrides[get_clock] = lambda: clock
    app.dependency_overrides[get_sender] = lambda: sender
    app.dependency_overrides[get_jobs] = InlineJobQueue
    return app


def client_with(
    container: Container, settings: Settings, clock: FixedClock, sender: MemorySender, **options: Any
) -> TestClient:
    app = make_app(dataclasses.replace(container, settings=settings), clock, sender)
    return TestClient(app, headers={"Origin": settings.origin}, **options)


@pytest.fixture
def app(container: Container, clock: FixedClock, sender: MemorySender) -> FastAPI:
    return make_app(container, clock, sender)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app, headers={"Origin": ORIGIN})


@pytest.fixture
def other_client(app: FastAPI) -> TestClient:
    return TestClient(app, headers={"Origin": ORIGIN})


@pytest.fixture
def learner(client: TestClient, db: Session, sender: MemorySender) -> TestClient:
    sign_in(client, db, sender)
    return client


@pytest.fixture
def db(container: Container) -> Iterator[Session]:
    with container.session_factory() as session:
        yield session


@pytest.fixture
def seeded(db: Session, clock: FixedClock) -> dict[str, int]:
    return content.seed(db, CONTENT_DIR, clock.now())


Counter = Callable[[], Any]


@pytest.fixture
def statements(container: Container) -> Callable[[], Any]:
    @contextmanager
    def count() -> Iterator[list[str]]:
        seen: list[str] = []

        def record(*args: Any) -> None:
            if args[2] != SET_TIMEOUTS:
                seen.append(args[2])

        event.listen(container.engine, "before_cursor_execute", record)
        try:
            yield seen
        finally:
            event.remove(container.engine, "before_cursor_execute", record)

    return count
