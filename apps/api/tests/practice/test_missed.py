from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.support import all_answers, play_set, run_practice, start_set

UNIT = "A2-T-01"
MISSED_ITEM = "A2-T-01-P03"


def missed(client: TestClient) -> dict[str, Any]:
    return dict(client.get("/api/practice/sets").json()["missed"])


def test_ac11_2_br31_a_wrong_first_try_is_missed_and_listed_first(learner: TestClient, db: Session) -> None:
    run_practice(learner, db, UNIT, right=2)

    card = missed(learner)
    run = start_set(learner, "missed")

    assert (card["questions"], card["skills"], card["minutes"]) == (1, ["tense"], 2)
    assert (run["ref"], run["total"], run["item"]["id"]) == ("missed", 1, MISSED_ITEM)


def test_br31_a_right_second_try_keeps_the_miss(learner: TestClient, db: Session) -> None:
    run = start_set(learner, "A2")
    target = run["item"]["id"]
    answers = all_answers(db)

    play_set(
        learner,
        run,
        lambda item_id, returned: answers[item_id] if returned or item_id != target else "no idea",
    )

    assert missed(learner)["questions"] == 1


def test_br31_a_right_first_try_later_clears_the_miss(learner: TestClient, db: Session) -> None:
    run_practice(learner, db, UNIT, right=2)
    answers = all_answers(db)

    done = play_set(learner, start_set(learner, "missed"), lambda item_id, _: answers[item_id])

    assert (done["status"], done["right"]) == ("done", 1)
    assert missed(learner)["questions"] == 0
    response = learner.post("/api/practice/sets/missed/runs")
    assert (response.status_code, response.json()["error"]["code"]) == (409, "nothing_to_practise")


def age(db: Session, days: int) -> None:
    db.execute(
        text("UPDATE practice_attempts SET answered_at = answered_at - make_interval(days => :days)"),
        {"days": days},
    )
    db.commit()


def test_br31_a_miss_older_than_60_days_drops_out(learner: TestClient, db: Session) -> None:
    run_practice(learner, db, UNIT, right=2)
    age(db, 59)
    kept = missed(learner)["questions"]

    age(db, 2)

    assert (kept, missed(learner)["questions"]) == (1, 0)


def test_br14_a_hidden_question_leaves_the_missed_set(learner: TestClient, db: Session) -> None:
    run_practice(learner, db, UNIT, right=2)
    db.execute(
        text("UPDATE content_practice_items SET status = 'retired' WHERE id = :id"), {"id": MISSED_ITEM}
    )
    db.commit()

    assert missed(learner)["questions"] == 0


def test_d70_the_missed_set_holds_at_most_ten(learner: TestClient, db: Session) -> None:
    for level in ("A1", "A2"):
        play_set(learner, start_set(learner, level), lambda *_: "no idea")

    card = missed(learner)

    assert (card["questions"], card["minutes"]) == (10, 5)
    assert start_set(learner, "missed")["total"] == 10


def test_br31_an_active_missed_run_resumes_after_its_misses_clear(learner: TestClient, db: Session) -> None:
    run_practice(learner, db, UNIT, right=2)
    run = start_set(learner, "missed")
    run_practice(learner, db, UNIT)

    card = missed(learner)
    again = start_set(learner, "missed", status=200)

    assert (card["questions"], card["run"]) == (1, {"id": run["id"], "position": 1, "total": 1})
    assert (again["id"], again["status"], again["total"]) == (run["id"], "active", 1)


def test_br31_the_missed_card_counts_its_active_run(learner: TestClient, db: Session) -> None:
    run_practice(learner, db, UNIT, right=1)
    run = start_set(learner, "missed")
    run_practice(learner, db, UNIT, right=2)

    card = missed(learner)

    assert (run["total"], card["questions"], card["minutes"]) == (2, 2, 2)
    assert card["run"] == {"id": run["id"], "position": 1, "total": 2}
