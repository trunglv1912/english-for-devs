from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock
from tests.conftest import Counter
from tests.phrases.conftest import set_card
from tests.study.test_review import seed_due_cards
from tests.support import phrase_queue, rate_phrase, resume_card

LIBRARY_STATEMENTS = 8
QUEUE_STATEMENTS = 10
RATE_STATEMENTS = 13
RESUME_STATEMENTS = 8


def test_nfr01_the_library_runs_a_bounded_number_of_statements(
    studied: TestClient, db: Session, evening: FixedClock, statements: Counter
) -> None:
    seed_due_cards(db, evening.now())

    with statements() as seen:
        assert studied.get("/api/phrases/library").status_code == 200

    assert len(seen) <= LIBRARY_STATEMENTS


def test_nfr01_the_queue_runs_a_bounded_number_of_statements(
    studied: TestClient, db: Session, evening: FixedClock, statements: Counter
) -> None:
    seed_due_cards(db, evening.now())

    with statements() as seen:
        assert studied.get("/api/phrases/review", params={"topic": "Meetings"}).status_code == 200

    assert len(seen) <= QUEUE_STATEMENTS


def test_nfr01_an_empty_queue_runs_a_bounded_number_of_statements(
    learner: TestClient, statements: Counter
) -> None:
    with statements() as seen:
        assert learner.get("/api/phrases/review").status_code == 200

    assert len(seen) <= QUEUE_STATEMENTS


def test_nfr01_a_rating_runs_a_bounded_number_of_statements(
    studied: TestClient, db: Session, evening: FixedClock, statements: Counter
) -> None:
    seed_due_cards(db, evening.now())
    card = phrase_queue(studied)["cards"][0]

    with statements() as seen:
        assert rate_phrase(studied, card["id"], "good").status_code == 200

    assert len(seen) <= RATE_STATEMENTS


def test_nfr01_a_resume_runs_a_bounded_number_of_statements(
    studied: TestClient, db: Session, evening: FixedClock, statements: Counter
) -> None:
    card = phrase_queue(studied)["cards"][0]
    set_card(db, card["item_id"], suspended_at=evening.now())

    with statements() as seen:
        assert resume_card(studied, card["id"]).status_code == 200

    assert len(seen) <= RESUME_STATEMENTS
