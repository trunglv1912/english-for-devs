from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import Counter
from tests.support import all_answers, answer, play_set, start_set

SETS_STATEMENTS = 10
START_SET_STATEMENTS = 13
SET_ANSWER_STATEMENTS = 10


def test_nfr01_the_set_list_runs_a_bounded_number_of_statements(
    learner: TestClient, db: Session, statements: Counter
) -> None:
    play_set(learner, start_set(learner, "A1"), lambda *_: "no idea")
    for set_id in ("missed", "A2", "B1"):
        start_set(learner, set_id)

    with statements() as seen:
        data = learner.get("/api/practice/sets").json()

    assert [row["run"] is not None for row in data["sets"]] == [False, True, True, False, False]
    assert len(seen) <= SETS_STATEMENTS


def test_nfr01_a_set_start_runs_a_bounded_number_of_statements(
    learner: TestClient, db: Session, statements: Counter
) -> None:
    play_set(learner, start_set(learner, "A1"), lambda *_: "no idea")

    with statements() as seen:
        assert start_set(learner, "missed")["total"] == 10

    assert len(seen) <= START_SET_STATEMENTS


def test_nfr01_a_returned_answer_runs_a_bounded_number_of_statements(
    learner: TestClient, db: Session, statements: Counter
) -> None:
    run = start_set(learner, "C1")
    answers = all_answers(db)
    for index in range(7):
        item_id = run["item"]["id"]
        result = answer(learner, run["id"], item_id, "no idea" if index == 0 else answers[item_id]).json()
        run = result["run"]
    assert run["returned"] == {"position": 1, "total": 1}

    with statements() as seen:
        assert answer(learner, run["id"], run["item"]["id"], "no idea").json()["run"]["status"] == "done"

    assert len(seen) <= SET_ANSWER_STATEMENTS
