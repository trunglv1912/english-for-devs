import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.config import Settings
from app.core.container import Container, build_container
from app.core.db import Timeouts, make_engine
from app.core.deps import DbDep
from tests.conftest import make_app
from tests.support import TEST_DATABASE_URL

FAST = Timeouts(statement_ms=100, lock_ms=100, connect_s=5)


def test_spec009_a_statement_over_the_timeout_is_cancelled() -> None:
    engine = make_engine(TEST_DATABASE_URL, FAST, max_overflow=0)
    with engine.connect() as connection:
        with pytest.raises(OperationalError, match="statement timeout"):
            connection.execute(text("SELECT pg_sleep(1)"))
        connection.rollback()
        assert connection.execute(text("SHOW statement_timeout")).scalar() == "100ms"
    engine.dispose()


def test_spec009_a_timed_out_query_answers_503(
    settings: Settings, clock: FixedClock, sender: MemorySender
) -> None:
    fast = build_container(settings.model_copy(update={"db_statement_timeout_ms": 100}))
    app: FastAPI = make_app(fast, clock, sender)

    @app.get("/api/test-slow")
    def slow(db: DbDep) -> None:
        db.execute(text("SELECT pg_sleep(1)"))

    response = TestClient(app).get("/api/test-slow")
    fast.close()

    assert (response.status_code, response.json()["error"]["code"]) == (503, "service_unavailable")


def test_spec009_jobs_get_a_longer_statement_timeout(settings: Settings, container: Container) -> None:
    assert settings.for_jobs().db_statement_timeout_ms == 60_000
    assert container.settings.db_statement_timeout_ms == 5000
