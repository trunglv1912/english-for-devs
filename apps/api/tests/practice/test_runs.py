import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import MemorySender
from app.modules.practice.models import PracticeRun
from tests.support import (
    ORIGIN,
    OTHER_EMAIL,
    ack,
    answer,
    onboard,
    self_check,
    sign_in,
    start_practice,
)

UNIT = "A2-T-01"
CHOOSE, FILL, REWRITE = "A2-T-01-P01", "A2-T-01-P02", "A2-T-01-P03"
HIDDEN = {"answer", "accept", "explain_vi"}
SAMPLE = "Yesterday I deployed the new version."


@pytest.fixture
def run(learner: TestClient) -> dict[str, Any]:
    ack(learner, UNIT, 1)
    ack(learner, UNIT, 2)
    return start_practice(learner, UNIT)


def error(response: Any) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def attempts(db: Session) -> list[tuple[str, str, str]]:
    rows = db.execute(
        text("SELECT item_id, outcome, graded_by FROM practice_attempts ORDER BY answered_at, item_id")
    )
    found = [(row.item_id, row.outcome, row.graded_by) for row in rows]
    db.rollback()
    return found


def rule_en(db: Session) -> str:
    rule = db.scalar(text("SELECT body->>'rule_en' FROM content_units WHERE id = :id"), {"id": UNIT})
    db.rollback()
    return str(rule)


def test_nfr08_items_never_carry_the_answer_before_an_attempt(
    learner: TestClient, run: dict[str, Any]
) -> None:
    assert run["item"] == {
        "id": CHOOSE,
        "type": "choose",
        "prompt": "We ___ the release last Friday.",
        "source": None,
        "options": ["ship", "shipped", "have shipped"],
        "audience": None,
    }
    assert (run["position"], run["total"], run["done"], run["right"], run["pending"]) == (1, 3, 0, 0, None)
    resumed = learner.get(f"/api/practice/runs/{run['id']}")
    assert resumed.json() == run
    assert not any(f'"{key}"' in resumed.text for key in HIDDEN)


def test_l10_br29_right_also_and_wrong_feedback(
    learner: TestClient, run: dict[str, Any], db: Session
) -> None:
    right = answer(learner, run["id"], CHOOSE, "  Shipped. ").json()
    wrong = answer(learner, run["id"], FILL, "writed").json()
    also = answer(learner, run["id"], REWRITE, "i deployed the new version yesterday").json()

    assert right["answer"] == {
        "id": right["answer"]["id"],
        "item_id": CHOOSE,
        "outcome": "right",
        "yours": "Shipped.",
        "sentence": "We shipped the release last Friday.",
        "why_vi": right["answer"]["why_vi"],
        "rule_en": None,
    }
    assert right["run"]["item"]["id"] == FILL
    assert (wrong["answer"]["outcome"], wrong["answer"]["sentence"]) == (
        "wrong",
        "I wrote the tests yesterday.",
    )
    assert wrong["answer"]["rule_en"] == rule_en(db)
    assert wrong["answer"]["why_vi"]
    assert (also["answer"]["outcome"], also["answer"]["sentence"]) == ("also", SAMPLE)
    assert also["run"] | {"id": run["id"]} == also["run"]
    assert (also["run"]["status"], also["run"]["right"], also["run"]["done"], also["run"]["item"]) == (
        "failed",
        2,
        3,
        None,
    )
    assert attempts(db) == [(CHOOSE, "right", "rule"), (FILL, "wrong", "rule"), (REWRITE, "also", "rule")]


@pytest.mark.parametrize(
    ("mine", "outcome", "status"), [(True, "right", "passed"), (False, "wrong", "failed")]
)
def test_d27_a_rewrite_without_a_listed_match_is_self_checked(
    learner: TestClient, run: dict[str, Any], db: Session, mine: bool, outcome: str, status: str
) -> None:
    answer(learner, run["id"], CHOOSE, "shipped")
    answer(learner, run["id"], FILL, "wrote")

    checked = answer(learner, run["id"], REWRITE, "Yesterday we deployed the new build.").json()
    resumed = learner.get(f"/api/practice/runs/{run['id']}").json()
    marked = self_check(learner, run["id"], checked["answer"]["id"], mine).json()

    assert (checked["answer"]["outcome"], checked["answer"]["sentence"]) == ("check", SAMPLE)
    assert checked["answer"]["rule_en"] is None
    assert (checked["run"]["status"], checked["run"]["done"], checked["run"]["item"]["id"]) == (
        "active",
        2,
        REWRITE,
    )
    assert checked["run"]["pending"] == checked["answer"]
    assert resumed["pending"] == checked["answer"]
    assert marked["answer"]["outcome"] == outcome
    assert (marked["run"]["status"], marked["run"]["pending"], marked["run"]["done"]) == (status, None, 3)
    assert attempts(db)[-1] == (REWRITE, outcome, "self")


def test_d27_self_check_on_a_rule_graded_answer_is_409(learner: TestClient, run: dict[str, Any]) -> None:
    graded = answer(learner, run["id"], CHOOSE, "shipped").json()

    response = self_check(learner, run["id"], graded["answer"]["id"], True)

    assert error(response) == (409, "answer_conflict")


def test_d27_x6_self_check_is_idempotent_and_a_change_is_409(
    learner: TestClient, run: dict[str, Any]
) -> None:
    answer(learner, run["id"], CHOOSE, "shipped")
    answer(learner, run["id"], FILL, "wrote")
    checked = answer(learner, run["id"], REWRITE, "We deployed it.").json()["answer"]

    first = self_check(learner, run["id"], checked["id"], True)
    repeat = self_check(learner, run["id"], checked["id"], True)
    changed = self_check(learner, run["id"], checked["id"], False)

    assert first.status_code == repeat.status_code == 200
    assert repeat.json() == first.json()
    assert error(changed) == (409, "answer_conflict")
    assert error(self_check(learner, run["id"], str(uuid.uuid4()), True)) == (404, "not_found")


def test_x6_a_pending_check_must_be_resolved_first(
    learner: TestClient, run: dict[str, Any], db: Session
) -> None:
    db.execute(
        text("UPDATE practice_runs SET item_ids = CAST(:ids AS jsonb)"),
        {"ids": f'["{REWRITE}", "{CHOOSE}", "{FILL}"]'},
    )
    db.commit()
    checked = answer(learner, run["id"], REWRITE, "We deployed it.").json()

    next_item = answer(learner, run["id"], CHOOSE, "shipped")
    same_item = answer(learner, run["id"], REWRITE, SAMPLE)

    assert (checked["answer"]["outcome"], checked["run"]["item"]["id"], checked["run"]["position"]) == (
        "check",
        REWRITE,
        1,
    )
    assert error(next_item) == error(same_item) == (409, "answer_conflict")
    resolved = self_check(learner, run["id"], checked["answer"]["id"], True).json()["run"]
    assert (resolved["item"]["id"], resolved["position"], resolved["right"]) == (CHOOSE, 2, 1)


def test_x6_the_same_answer_id_twice_changes_nothing(
    learner: TestClient, run: dict[str, Any], db: Session
) -> None:
    answer_id = str(uuid.uuid4())

    first = answer(learner, run["id"], CHOOSE, "ship", answer_id)
    repeat = answer(learner, run["id"], CHOOSE, "ship", answer_id)
    other_text = answer(learner, run["id"], CHOOSE, "shipped", answer_id)
    other_id = answer(learner, run["id"], CHOOSE, "shipped")

    assert first.status_code == repeat.status_code == 200
    assert repeat.json() == first.json()
    assert error(other_text) == (409, "answer_conflict")
    assert error(other_id) == (409, "answer_conflict")
    assert attempts(db) == [(CHOOSE, "wrong", "rule")]


def test_x6_the_last_answer_replayed_after_the_run_finished_is_200(
    learner: TestClient, run: dict[str, Any]
) -> None:
    answer(learner, run["id"], CHOOSE, "shipped")
    answer(learner, run["id"], FILL, "wrote")
    last_id = str(uuid.uuid4())
    last = answer(learner, run["id"], REWRITE, SAMPLE, last_id)

    replay = answer(learner, run["id"], REWRITE, SAMPLE, last_id)

    assert last.json()["run"]["status"] == "passed"
    assert replay.status_code == 200
    assert replay.json() == last.json()


def test_x6_an_item_that_is_not_current_is_409(learner: TestClient, run: dict[str, Any]) -> None:
    ahead = answer(learner, run["id"], FILL, "wrote")
    unknown = answer(learner, run["id"], "A2-T-02-P01", "was checking")

    assert error(ahead) == error(unknown) == (409, "item_not_in_run")


def test_x6_a_finished_run_is_409(learner: TestClient, run: dict[str, Any]) -> None:
    for item_id, reply in ((CHOOSE, "shipped"), (FILL, "wrote"), (REWRITE, SAMPLE)):
        answer(learner, run["id"], item_id, reply)

    response = answer(learner, run["id"], CHOOSE, "shipped")

    assert error(response) == (409, "run_not_active")


def test_x6_an_answer_id_from_another_run_is_409(
    learner: TestClient, run: dict[str, Any], db: Session
) -> None:
    answer_id = str(uuid.uuid4())
    for item_id, reply in ((CHOOSE, "shipped"), (FILL, "wrote")):
        answer(learner, run["id"], item_id, reply)
    answer(learner, run["id"], REWRITE, SAMPLE, answer_id)
    rerun = start_practice(learner, UNIT)

    response = answer(learner, rerun["id"], CHOOSE, "shipped", answer_id)

    assert error(response) == (409, "answer_conflict")


@pytest.mark.parametrize("reply", ["", "   ", "x" * 301, "ship\x00ped"])
def test_x6_an_empty_too_long_or_nul_answer_is_422(
    learner: TestClient, run: dict[str, Any], reply: str
) -> None:
    assert error(answer(learner, run["id"], CHOOSE, reply)) == (422, "invalid_request")


def set_status(db: Session, status: str, *item_ids: str) -> None:
    db.execute(
        text("UPDATE content_practice_items SET status = :status WHERE id = ANY(:ids)"),
        {"status": status, "ids": list(item_ids)},
    )
    db.commit()


def stored(db: Session, run_id: str) -> tuple[str, list[str], int | None]:
    row = db.execute(
        text("SELECT status, item_ids, right_count FROM practice_runs WHERE id = :id"), {"id": run_id}
    ).one()
    db.rollback()
    return row.status, row.item_ids, row.right_count


def test_m1_a_run_finishes_on_load_when_its_other_items_are_retired(
    learner: TestClient, run: dict[str, Any], db: Session
) -> None:
    answer(learner, run["id"], CHOOSE, "shipped")
    set_status(db, "retired", FILL, REWRITE)

    loaded = learner.get(f"/api/practice/runs/{run['id']}").json()

    assert (loaded["status"], loaded["total"], loaded["done"], loaded["right"], loaded["item"]) == (
        "passed",
        1,
        1,
        1,
        None,
    )
    assert stored(db, run["id"]) == ("passed", [CHOOSE], 1)


def test_m1_start_finishes_a_run_whose_other_items_are_retired(
    learner: TestClient, run: dict[str, Any], db: Session
) -> None:
    answer(learner, run["id"], CHOOSE, "shipped")
    set_status(db, "retired", FILL, REWRITE)

    fresh = start_practice(learner, UNIT)

    assert fresh["id"] != run["id"]
    assert (fresh["status"], fresh["total"], fresh["done"]) == ("active", 1, 0)
    assert stored(db, run["id"]) == ("passed", [CHOOSE], 1)


def test_m1_a_run_with_every_item_retired_never_finishes_and_start_reuses_it(
    learner: TestClient, db: Session
) -> None:
    ack(learner, UNIT, 1)
    ack(learner, UNIT, 2)
    set_status(db, "retired", FILL, REWRITE)
    run = start_practice(learner, UNIT)
    set_status(db, "retired", CHOOSE)
    empty = learner.get(f"/api/practice/runs/{run['id']}").json()
    set_status(db, "draft", FILL, REWRITE)

    again = start_practice(learner, UNIT, status=200)

    assert (empty["status"], empty["total"], empty["item"]) == ("active", 0, None)
    assert stored(db, run["id"]) == ("active", [FILL, REWRITE], 0)
    assert (again["id"], again["status"], again["total"], again["item"]["id"]) == (
        run["id"],
        "active",
        2,
        FILL,
    )


def test_m1_a_pending_check_on_a_retired_item_is_dropped(
    learner: TestClient, run: dict[str, Any], db: Session
) -> None:
    answer(learner, run["id"], CHOOSE, "shipped")
    answer(learner, run["id"], FILL, "wrote")
    answer(learner, run["id"], REWRITE, "Yesterday we deployed the new build.")
    set_status(db, "retired", REWRITE)

    loaded = learner.get(f"/api/practice/runs/{run['id']}")
    unit = learner.get(f"/api/tenses/units/{UNIT}")

    assert (loaded.status_code, unit.status_code) == (200, 200)
    assert (loaded.json()["status"], loaded.json()["pending"], loaded.json()["total"]) == ("passed", None, 2)
    assert unit.json()["practice"]["run"] is None
    assert unit.json()["practice"]["best"] == {"right": 2, "total": 2}


def test_m1_results_skip_a_finished_run_without_items(
    learner: TestClient, run: dict[str, Any], db: Session
) -> None:
    db.execute(
        text(
            "UPDATE practice_runs SET status = 'failed', item_ids = '[]'::jsonb, right_count = 0,"
            " finished_at = started_at WHERE id = :id"
        ),
        {"id": run["id"]},
    )
    db.commit()

    unit = learner.get(f"/api/tenses/units/{UNIT}")

    assert unit.status_code == 200
    assert (unit.json()["practice"]["best"], unit.json()["practice"]["passed"]) == (None, False)


@pytest.mark.parametrize(
    "change",
    [{"right_count": -1}, {"finished_at": func.now()}, {"status": "passed"}],
)
def test_m1_the_database_rejects_an_inconsistent_run(
    run: dict[str, Any], db: Session, change: dict[str, object]
) -> None:
    with pytest.raises(IntegrityError):
        db.execute(update(PracticeRun).where(PracticeRun.id == uuid.UUID(run["id"])).values(change))
    db.rollback()


def test_x6_two_concurrent_starts_give_one_active_run(app: FastAPI, learner: TestClient, db: Session) -> None:
    ack(learner, UNIT, 1)
    ack(learner, UNIT, 2)
    tabs = [TestClient(app, headers={"Origin": ORIGIN}, cookies=dict(learner.cookies)) for _ in range(4)]
    barrier = threading.Barrier(len(tabs))

    def press(tab: TestClient) -> tuple[int, str]:
        barrier.wait()
        response = tab.post(f"/api/tenses/units/{UNIT}/practice")
        return response.status_code, response.json()["id"]

    with ThreadPoolExecutor(len(tabs)) as pool:
        results = list(pool.map(press, tabs))

    assert sorted(status for status, _ in results) == [200, 200, 200, 201]
    assert len({run_id for _, run_id in results}) == 1
    assert db.scalar(text("SELECT count(*) FROM practice_runs")) == 1


def test_nfr05_the_answer_text_is_never_logged(
    learner: TestClient, run: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    secret = "deployed the payments hotfix for the client"

    with caplog.at_level("DEBUG"):
        answer(learner, run["id"], CHOOSE, secret)

    assert caplog.records
    assert secret not in caplog.text


def test_nfr08_another_learner_s_run_and_answer_are_404(
    learner: TestClient, other_client: TestClient, run: dict[str, Any], db: Session, sender: MemorySender
) -> None:
    mine = answer(learner, run["id"], CHOOSE, "shipped").json()["answer"]
    onboard(other_client, db, sender, OTHER_EMAIL)
    path = f"/api/practice/runs/{run['id']}"

    responses = [
        other_client.get(path),
        answer(other_client, run["id"], FILL, "wrote"),
        self_check(other_client, run["id"], mine["id"], True),
        other_client.get(f"/api/practice/runs/{uuid.uuid4()}"),
    ]

    assert [error(response) for response in responses] == [(404, "not_found")] * 4
    assert attempts(db) == [(CHOOSE, "right", "rule")]


def test_403_practice_routes_need_a_finished_onboarding(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    sign_in(client, db, sender)
    run_id = uuid.uuid4()

    responses = [
        client.get(f"/api/practice/runs/{run_id}"),
        answer(client, str(run_id), CHOOSE, "shipped"),
        self_check(client, str(run_id), str(uuid.uuid4()), True),
    ]

    assert [error(response) for response in responses] == [(403, "onboarding_required")] * 3
