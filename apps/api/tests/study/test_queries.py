from datetime import timedelta

from fastapi.testclient import TestClient

from app.adapters.memory.fakes import FixedClock
from tests.conftest import Counter
from tests.support import finish_session, rate, start_session, warm_up

TODAY_STATEMENTS = 27
REVIEW_STATEMENTS = 12


def test_nfr01_today_runs_a_bounded_number_of_statements(
    learner: TestClient, evening: FixedClock, statements: Counter
) -> None:
    finish_session(learner)
    evening.advance(timedelta(days=1))
    start_session(learner)

    with statements() as seen:
        assert learner.get("/api/study/today").status_code == 200

    assert len(seen) <= TODAY_STATEMENTS


def test_nfr01_a_review_runs_a_bounded_number_of_statements(learner: TestClient, statements: Counter) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]

    with statements() as seen:
        assert rate(learner, session["id"], card["id"], "good").status_code == 200

    assert len(seen) <= REVIEW_STATEMENTS
