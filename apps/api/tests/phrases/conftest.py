from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text, update
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.modules.phrases.models import SrsCard
from tests.support import finish_session, onboard

EVENING = datetime(2026, 11, 28, 14, 30, tzinfo=UTC)
GOOD_DAYS = 2


@pytest.fixture(autouse=True)
def evening(clock: FixedClock, seeded: dict[str, int]) -> FixedClock:
    clock.current = EVENING
    return clock


@pytest.fixture
def learner(client: TestClient, db: Session, sender: MemorySender) -> TestClient:
    onboard(client, db, sender)
    return client


@pytest.fixture
def studied(learner: TestClient, evening: FixedClock) -> TestClient:
    finish_session(learner)
    evening.advance(timedelta(days=GOOD_DAYS))
    return learner


def cards(db: Session) -> list[dict[str, Any]]:
    rows = db.execute(text("SELECT * FROM srs_cards ORDER BY introduced_on, item_id")).mappings().all()
    db.rollback()
    return [dict(row) for row in rows]


def card_of(db: Session, item_id: str) -> dict[str, Any]:
    return next(card for card in cards(db) if card["item_id"] == item_id)


def set_card(db: Session, item_id: str, **values: Any) -> None:
    db.execute(update(SrsCard).where(SrsCard.item_id == item_id).values(**values))
    db.commit()


def reviews(db: Session) -> list[dict[str, Any]]:
    rows = db.execute(text("SELECT * FROM srs_reviews ORDER BY reviewed_at, created_at")).mappings().all()
    db.rollback()
    return [dict(row) for row in rows]
