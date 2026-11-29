from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import Counter
from tests.support import ack, answer, pass_unit, right_answers, run_practice, start_practice

UNIT_STATEMENTS = 10
ANSWER_STATEMENTS = 10
PATH_STATEMENTS = 6
UNIT = "A2-T-02"


def test_nfr01_the_unit_with_an_active_run_runs_a_bounded_number_of_statements(
    learner: TestClient, db: Session, statements: Counter
) -> None:
    pass_unit(learner, db, "A2-T-01")
    run_practice(learner, db, UNIT, right=0)
    run = start_practice(learner, UNIT)
    first = next(iter(right_answers(db, UNIT).items()))
    answer(learner, run["id"], *first)

    with statements() as seen:
        assert learner.get(f"/api/tenses/units/{UNIT}").json()["practice"]["run"]["done"] == 1

    assert len(seen) <= UNIT_STATEMENTS


def test_nfr01_an_answer_runs_a_bounded_number_of_statements(
    learner: TestClient, db: Session, statements: Counter
) -> None:
    ack(learner, "A2-T-01", 1)
    ack(learner, "A2-T-01", 2)
    run = start_practice(learner, "A2-T-01")
    items = list(right_answers(db, "A2-T-01"))
    answer(learner, run["id"], items[0], "shipped")
    answer(learner, run["id"], items[1], "wrote")

    with statements() as seen:
        response = answer(learner, run["id"], items[2], "no idea")
        assert response.json()["run"]["status"] == "active"

    assert len(seen) <= ANSWER_STATEMENTS


def test_nfr01_a_wrong_last_answer_runs_a_bounded_number_of_statements(
    learner: TestClient, db: Session, statements: Counter
) -> None:
    ack(learner, "A2-T-01", 1)
    ack(learner, "A2-T-01", 2)
    run = start_practice(learner, "A2-T-01")
    items = list(right_answers(db, "A2-T-01"))
    answer(learner, run["id"], items[0], "shipped")

    with statements() as seen:
        assert answer(learner, run["id"], items[1], "writed").json()["answer"]["outcome"] == "wrong"

    assert len(seen) <= ANSWER_STATEMENTS


def test_nfr01_the_path_runs_a_bounded_number_of_statements(
    learner: TestClient, db: Session, statements: Counter
) -> None:
    pass_unit(learner, db, "A2-T-01")

    with statements() as seen:
        assert learner.get("/api/tenses/path").status_code == 200

    assert len(seen) <= PATH_STATEMENTS
