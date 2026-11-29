from datetime import timedelta

from fastapi.testclient import TestClient

from app.adapters.memory.fakes import FixedClock
from tests.conftest import Counter
from tests.support import ack, complete, finish_session, rate, rate_all, start_session, warm_up

TODAY_STATEMENTS = 27
PRACTICE_START_STATEMENTS = 16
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


def test_nfr01_today_with_a_running_practice_step_runs_a_bounded_number_of_statements(
    learner: TestClient, evening: FixedClock, statements: Counter
) -> None:
    finish_session(learner)
    evening.advance(timedelta(days=1))
    session = start_session(learner)
    rate_all(learner, session["id"])
    complete(learner, session["id"], 1)
    ack(learner, session["steps"][1]["unit_id"], session["steps"][1]["unit_step"])
    complete(learner, session["id"], 2)

    with statements() as started:
        assert learner.post(f"/api/study/sessions/{session['id']}/practice").status_code == 201
    with statements() as seen:
        assert learner.get("/api/study/today").json()["active"]["steps"][2]["run_id"] is not None

    assert len(started) <= PRACTICE_START_STATEMENTS
    assert len(seen) <= TODAY_STATEMENTS
