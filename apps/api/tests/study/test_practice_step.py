from datetime import timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from tests.support import (
    OTHER_EMAIL,
    ack,
    all_answers,
    complete,
    onboard,
    pass_unit,
    play_set,
    rate_all,
    run_practice,
    start_session,
    start_set,
)

FIRST_UNIT = "A2-T-01"


def error(response: Any) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def plan_practice(client: TestClient) -> dict[str, Any] | None:
    steps = client.get("/api/study/today").json()["plan"]["steps"]
    return next((step for step in steps if step["kind"] == "practice"), None)


def start_practice(client: TestClient, session_id: str, status: int = 201) -> dict[str, Any]:
    response = client.post(f"/api/study/sessions/{session_id}/practice")
    assert response.status_code == status, response.text
    return dict(response.json())


def to_practice(client: TestClient) -> dict[str, Any]:
    session = start_session(client)
    rate_all(client, session["id"])
    complete(client, session["id"], 1)
    ack(client, FIRST_UNIT, 1)
    return dict(complete(client, session["id"], 2).json())


def test_br32_d73_the_plan_adds_the_level_set_of_the_current_unit(learner: TestClient) -> None:
    assert plan_practice(learner) == {
        "kind": "practice",
        "minutes": 4,
        "set_id": "A2",
        "set_kind": "level",
        "level": "A2",
        "questions": 7,
    }


def test_br32_the_level_follows_the_current_tense_unit(learner: TestClient, db: Session) -> None:
    for number in range(1, 6):
        pass_unit(learner, db, f"A2-T-0{number}")

    assert (plan_practice(learner) or {})["set_id"] == "B1"


def test_br32_three_misses_make_the_missed_set_the_practice_step(learner: TestClient, db: Session) -> None:
    run_practice(learner, db, FIRST_UNIT, right=1)
    two = plan_practice(learner)
    run_practice(learner, db, FIRST_UNIT, right=0)

    assert (two or {})["set_id"] == "A2"
    assert plan_practice(learner) == {
        "kind": "practice",
        "minutes": 2,
        "set_id": "missed",
        "set_kind": "missed",
        "level": None,
        "questions": 3,
    }


def test_ac01_2_br32_the_session_stores_and_runs_its_practice_step(learner: TestClient, db: Session) -> None:
    session = to_practice(learner)
    resumed = start_session(learner, status=200)

    run = start_practice(learner, session["id"])
    again = start_practice(learner, session["id"], status=200)
    stored = learner.get("/api/study/today").json()["active"]["steps"][2]

    assert resumed["steps"][2] == {
        "position": 3,
        "kind": "practice",
        "status": "pending",
        "minutes": 4,
        "set_id": "A2",
        "set_kind": "level",
        "level": "A2",
        "total": 7,
        "done": 0,
        "run_id": None,
        "available": True,
    }
    assert (run["kind"], run["ref"], run["total"], run["status"]) == ("set", "A2", 7, "active")
    assert again["id"] == run["id"]
    assert (stored["run_id"], stored["total"], stored["done"]) == (run["id"], 7, 0)


def test_ac01_5_br32_the_step_finishes_with_its_run_and_feeds_the_summary(
    learner: TestClient, db: Session
) -> None:
    session = to_practice(learner)
    run = start_practice(learner, session["id"])
    early = complete(learner, session["id"], 3)
    answers = all_answers(db)
    first = run["item"]["id"]

    play_set(
        learner,
        run,
        lambda item_id, returned: "no idea" if item_id == first and not returned else answers[item_id],
    )
    done = complete(learner, session["id"], 3).json()

    assert error(early) == (409, "step_not_finished")
    assert (done["status"], done["steps"][2]["status"], done["steps"][2]["done"]) == ("finished", "done", 7)
    assert done["summary"]["practice"] == {
        "set_id": "A2",
        "set_kind": "level",
        "right": 6,
        "total": 7,
        "returned": 1,
    }


def test_br32_a_learn_run_of_the_same_set_is_resumed_by_the_session(learner: TestClient) -> None:
    learn = start_set(learner, "A2")
    session = to_practice(learner)

    run = start_practice(learner, session["id"], status=200)

    assert (run["id"], run["total"]) == (learn["id"], 10)


def test_br32_a_step_with_no_set_left_is_finished_and_unavailable(learner: TestClient, db: Session) -> None:
    session = to_practice(learner)
    db.execute(
        text("UPDATE content_practice_items SET status = 'retired' WHERE level = 'A2' AND unit_id <> :unit"),
        {"unit": FIRST_UNIT},
    )
    db.commit()

    step = learner.get("/api/study/today").json()["active"]["steps"][2]
    response = learner.post(f"/api/study/sessions/{session['id']}/practice")
    done = complete(learner, session["id"], 3)

    assert (step["available"], step["run_id"]) == (False, None)
    assert error(response) == (409, "nothing_to_practise")
    assert done.json()["status"] == "finished"
    assert done.json()["summary"]["practice"] is None


def test_br32_the_practice_step_waits_for_the_earlier_steps(learner: TestClient) -> None:
    session = start_session(learner)

    assert error(learner.post(f"/api/study/sessions/{session['id']}/practice")) == (409, "step_out_of_order")


def test_t1_an_expired_session_cannot_start_its_practice(learner: TestClient, evening: FixedClock) -> None:
    session = to_practice(learner)
    evening.advance(timedelta(days=1))

    assert error(learner.post(f"/api/study/sessions/{session['id']}/practice")) == (409, "session_not_active")


def test_nfr08_another_learner_s_session_practice_is_404(
    learner: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    session = to_practice(learner)
    onboard(other_client, db, sender, OTHER_EMAIL)

    assert error(other_client.post(f"/api/study/sessions/{session['id']}/practice")) == (404, "not_found")


def run_items(db: Session, run_id: str) -> list[str]:
    ids = db.scalar(text("SELECT item_ids FROM practice_runs WHERE id = :id"), {"id": run_id})
    db.rollback()
    return list(ids)


def set_runs(db: Session) -> int:
    count = db.scalar(text("SELECT count(*) FROM practice_runs WHERE kind = 'set'"))
    db.rollback()
    return int(count or 0)


def test_br32_a_session_run_with_no_visible_item_gets_a_fresh_pick(learner: TestClient, db: Session) -> None:
    session = to_practice(learner)
    run = start_practice(learner, session["id"])
    old = run_items(db, run["id"])
    db.execute(
        text("UPDATE content_practice_items SET status = 'retired' WHERE id = ANY(:ids)"), {"ids": old}
    )
    db.commit()

    again = start_practice(learner, session["id"], status=200)
    step = learner.get("/api/study/today").json()["active"]["steps"][2]

    assert (again["id"], again["status"], again["position"]) == (run["id"], "active", 1)
    assert again["total"] > 0
    assert set(run_items(db, run["id"])).isdisjoint(old)
    assert (step["run_id"], step["total"]) == (run["id"], again["total"])


def test_t1_br32_restart_carries_a_started_practice_run(learner: TestClient, db: Session) -> None:
    session = to_practice(learner)
    run = start_practice(learner, session["id"])

    restarted = start_session(learner, restart=True)

    assert restarted["id"] != session["id"]
    assert [step["kind"] for step in restarted["steps"]][-1] == "practice"
    assert (restarted["steps"][-1]["run_id"], restarted["steps"][-1]["status"]) == (run["id"], "pending")
    assert set_runs(db) == 1


def test_t1_br32_restart_carries_a_done_practice_run(learner: TestClient, db: Session) -> None:
    session = to_practice(learner)
    answers = all_answers(db)
    done = play_set(learner, start_practice(learner, session["id"]), lambda item_id, _: answers[item_id])

    restarted = start_session(learner, restart=True)
    step = restarted["steps"][-1]

    assert done["status"] == "done"
    assert (step["kind"], step["run_id"], step["done"], step["total"]) == ("practice", done["id"], 7, 7)
    assert set_runs(db) == 1
