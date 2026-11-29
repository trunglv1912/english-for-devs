from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from tests.support import onboard

EVENING = datetime(2026, 11, 28, 14, 30, tzinfo=UTC)


@pytest.fixture(autouse=True)
def evening(clock: FixedClock, seeded: dict[str, int]) -> FixedClock:
    clock.current = EVENING
    return clock


@pytest.fixture
def learner(client: TestClient, db: Session, sender: MemorySender) -> TestClient:
    onboard(client, db, sender)
    return client


@pytest.fixture
def no_practice_sets(db: Session) -> None:
    db.execute(text("UPDATE content_practice_items SET status = 'retired' WHERE unit_id <> 'A2-T-01'"))
    db.commit()
