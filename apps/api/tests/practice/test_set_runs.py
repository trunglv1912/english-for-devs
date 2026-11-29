import uuid
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import MemorySender
from tests.support import (
    OTHER_EMAIL,
    all_answers,
    answer,
    onboard,
    play_set,
    run_practice,
    self_check,
    start_set,
)

LEVELS = ["A1", "A2", "B1", "B2", "C1"]


def error(response: Any) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def tries(db: Session, run_id: str) -> list[tuple[str, int, str]]:
    rows = db.execute(
        text(
            "SELECT item_id, attempt_no, outcome FROM practice_attempts WHERE run_id = :id"
            " ORDER BY answered_at, attempt_no, item_id"
        ),
        {"id": run_id},
    )
    found = [(row.item_id, row.attempt_no, row.outcome) for row in rows]
    db.rollback()
    return found


def item_types(db: Session, ids: list[str]) -> list[str]:
    types: dict[str, str] = {
        row.id: row.type for row in db.execute(text("SELECT id, type FROM content_practice_items"))
    }
    db.rollback()
    return [types[item_id] for item_id in ids]


def run_ids(db: Session, run_id: str) -> list[str]:
    ids = db.scalar(text("SELECT item_ids FROM practice_runs WHERE id = :id"), {"id": run_id})
    db.rollback()
    return list(ids)


def test_ac11_1_d67_one_set_per_level_after_the_missed_card(learner: TestClient) -> None:
    data = learner.get("/api/practice/sets").json()

    assert data["missed"] == {
        "id": "missed",
        "kind": "missed",
        "level": None,
        "skills": [],
        "questions": 0,
        "minutes": 2,
        "run": None,
    }
    assert [(row["id"], row["kind"], row["level"]) for row in data["sets"]] == [
        (level, "level", level) for level in LEVELS
    ]
    assert [(row["questions"], row["minutes"]) for row in data["sets"]] == [(10, 5)] * 4 + [(7, 4)]
    assert {tuple(row["skills"]) for row in data["sets"]} == {("tense", "pattern")}


def test_ac11_5_br30_start_returns_the_active_run_at_its_current_question(
    learner: TestClient, db: Session
) -> None:
    run = start_set(learner, "B1")
    answers = all_answers(db)
    for _ in range(3):
        run = answer(learner, run["id"], run["item"]["id"], answers[run["item"]["id"]]).json()["run"]

    again = start_set(learner, "B1", status=200)
    listed = learner.get("/api/practice/sets").json()["sets"][2]

    assert (again["id"], again["kind"], again["ref"], again["status"]) == (run["id"], "set", "B1", "active")
    assert (again["position"], again["total"], again["done"], again["returned"]) == (4, 10, 3, None)
    assert listed["run"] == {"id": run["id"], "position": 4, "total": 10}


def test_ac11_3_br30_question_types_take_turns(learner: TestClient, db: Session) -> None:
    run = start_set(learner, "B1")

    types = item_types(db, run_ids(db, run["id"]))

    assert types[:3] == ["choose", "fill", "rewrite"]
    assert all(
        types[index] != types[index - 1] or len(set(types[index:])) == 1 for index in range(1, len(types))
    )


def test_ac11_4_br30_a_missed_question_returns_once_after_the_last_new_one(
    learner: TestClient, db: Session
) -> None:
    run = start_set(learner, "A2")
    first, third = run_ids(db, run["id"])[0], run_ids(db, run["id"])[2]
    answers = all_answers(db)
    seen: list[dict[str, Any]] = []

    def reply(item_id: str, returned: bool) -> str:
        return "no idea" if item_id in (first, third) and not returned else answers[item_id]

    done = play_set(learner, run, reply, seen)

    returned = [step for step in seen if step["returned"]]
    assert [(step["item"]["id"], step["returned"], step["position"]) for step in returned] == [
        (first, {"position": 1, "total": 2}, 10),
        (third, {"position": 2, "total": 2}, 10),
    ]
    assert (done["status"], done["right"], done["done"], done["total"], done["item"]) == (
        "done",
        8,
        10,
        10,
        None,
    )
    assert sorted(row for row in tries(db, run["id"]) if row[1] == 2) == sorted(
        [(first, 2, "right"), (third, 2, "right")]
    )
    assert len(tries(db, run["id"])) == 12


def test_br30_a_set_without_misses_is_done_after_the_last_new_question(
    learner: TestClient, db: Session
) -> None:
    answers = all_answers(db)

    done = play_set(learner, start_set(learner, "C1"), lambda item_id, _: answers[item_id])

    assert (done["status"], done["right"], done["total"]) == ("done", 7, 7)
    assert learner.get("/api/practice/sets").json()["sets"][4]["run"] is None


def test_br30_a_self_checked_rewrite_returns_and_is_self_checked_again(
    learner: TestClient, db: Session
) -> None:
    run = start_set(learner, "B1")
    answers = all_answers(db)
    rewrite = next(item for item in run_ids(db, run["id"]) if item_types(db, [item])[0] == "rewrite")

    def reply(item_id: str, returned: bool) -> str:
        return "Something else entirely." if item_id == rewrite else answers[item_id]

    done = play_set(learner, run, reply, marks={rewrite: [False, True]})

    assert [row for row in tries(db, run["id"]) if row[0] == rewrite] == [
        (rewrite, 1, "wrong"),
        (rewrite, 2, "right"),
    ]
    assert (done["status"], done["right"]) == ("done", 9)


def test_x6_replays_conflicts_and_items_out_of_turn(learner: TestClient, db: Session) -> None:
    run = start_set(learner, "B1")
    answers = all_answers(db)
    ids = run_ids(db, run["id"])
    answer_id = str(uuid.uuid4())
    first = answer(learner, run["id"], ids[0], "no idea", answer_id)
    if first.json()["answer"]["outcome"] == "check":
        self_check(learner, run["id"], answer_id, False)

    replay = answer(learner, run["id"], ids[0], "no idea", answer_id)
    changed = answer(learner, run["id"], ids[0], answers[ids[0]], answer_id)
    again = answer(learner, run["id"], ids[0], answers[ids[0]])
    ahead = answer(learner, run["id"], ids[2], answers[ids[2]])

    assert (replay.status_code, replay.json()["answer"]["id"]) == (200, answer_id)
    assert error(changed) == error(again) == (409, "answer_conflict")
    assert error(ahead) == (409, "item_not_in_run")


def test_404_unknown_sets_and_422_bad_ids(learner: TestClient, db: Session) -> None:
    db.execute(text("UPDATE content_practice_items SET status = 'retired' WHERE id = 'C1-T-01-P01'"))
    db.commit()

    unknown = learner.post("/api/practice/sets/Z9/runs")
    small = learner.post("/api/practice/sets/C1/runs")
    bad = learner.post("/api/practice/sets/not-a-set/runs")
    missed = learner.post("/api/practice/sets/missed/runs")

    assert error(unknown) == error(small) == (404, "not_found")
    assert error(bad) == (422, "invalid_request")
    assert error(missed) == (409, "nothing_to_practise")
    assert [row["id"] for row in learner.get("/api/practice/sets").json()["sets"]] == LEVELS[:4]


def test_br30_a_run_left_with_no_visible_item_gets_a_fresh_pick(learner: TestClient, db: Session) -> None:
    run = start_set(learner, "B1")
    old = run_ids(db, run["id"])
    answer(learner, run["id"], old[0], all_answers(db)[old[0]])
    db.execute(
        text("UPDATE content_practice_items SET status = 'retired' WHERE id = ANY(:ids)"), {"ids": old}
    )
    db.commit()

    again = start_set(learner, "B1", status=200)

    assert (again["id"], again["total"], again["position"]) == (run["id"], 10, 1)
    assert set(run_ids(db, run["id"])).isdisjoint(old)
    assert tries(db, run["id"]) == []


def test_nfr08_another_learner_s_set_run_is_theirs(
    learner: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    run = start_set(learner, "B1")
    onboard(other_client, db, sender, OTHER_EMAIL)

    listed = other_client.get("/api/practice/sets").json()["sets"][2]
    response = other_client.get(f"/api/practice/runs/{run['id']}")
    theirs = start_set(other_client, "B1")

    assert listed["run"] is None
    assert error(response) == (404, "not_found")
    assert theirs["id"] != run["id"]


def test_set_routes_need_a_session(client: TestClient) -> None:
    responses = [client.get("/api/practice/sets"), client.post("/api/practice/sets/B1/runs")]

    assert [response.status_code for response in responses] == [401, 401]


def miss(client: TestClient, run: dict[str, Any], item_id: str) -> dict[str, Any]:
    result = answer(client, run["id"], item_id, "no idea", attempt_no=1).json()
    if result["answer"]["outcome"] == "check":
        result = self_check(client, run["id"], result["answer"]["id"], False).json()
    return dict(result["run"])


def test_x6_a_stale_first_try_on_the_last_question_is_409(learner: TestClient, db: Session) -> None:
    run = start_set(learner, "C1")
    answers = all_answers(db)
    for _ in range(6):
        run = answer(learner, run["id"], run["item"]["id"], answers[run["item"]["id"]]).json()["run"]
    last = run["item"]["id"]

    returned = miss(learner, run, last)
    stale = answer(learner, run["id"], last, answers[last], attempt_no=1)
    second = answer(learner, run["id"], last, answers[last], attempt_no=2)

    assert (returned["item"]["id"], returned["returned"]) == (last, {"position": 1, "total": 1})
    assert error(stale) == (409, "answer_conflict")
    assert second.json()["run"]["status"] == "done"
    assert [row for row in tries(db, run["id"]) if row[0] == last] == [(last, 1, "wrong"), (last, 2, "right")]


def test_x6_a_stale_first_try_in_a_one_question_missed_set_is_409(learner: TestClient, db: Session) -> None:
    run_practice(learner, db, "A2-T-01", right=2)
    run = start_set(learner, "missed")
    item_id = run["item"]["id"]

    returned = miss(learner, run, item_id)
    stale = answer(learner, run["id"], item_id, "Yesterday I deployed the new version.", attempt_no=1)

    assert (returned["status"], returned["returned"]) == ("active", {"position": 1, "total": 1})
    assert error(stale) == (409, "answer_conflict")
    assert learner.get(f"/api/practice/runs/{run['id']}").json()["status"] == "active"


def test_br30_an_active_run_resumes_after_its_level_drops_below_seven(
    learner: TestClient, db: Session
) -> None:
    run = start_set(learner, "C1")
    db.execute(text("UPDATE content_practice_items SET status = 'retired' WHERE id = 'C1-T-01-P01'"))
    db.commit()

    card = learner.get("/api/practice/sets").json()["sets"][-1]
    again = start_set(learner, "C1", status=200)

    assert (card["id"], card["questions"], card["minutes"]) == ("C1", 6, 3)
    assert card["run"] == {"id": run["id"], "position": 1, "total": 6}
    assert (again["id"], again["total"]) == (run["id"], 6)
