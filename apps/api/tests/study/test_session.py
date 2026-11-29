import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import column, text, update
from sqlalchemy import table as sa_table
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.modules.practice import service as practice
from app.modules.study import service as study
from app.modules.study.schemas import SessionKind, SessionOut, StoredStep
from app.modules.tenses import service as tenses
from tests.conftest import client_with
from tests.support import (
    ORIGIN,
    OTHER_EMAIL,
    ack,
    complete,
    finish_session,
    onboard,
    production,
    rate,
    rate_all,
    run_practice,
    start_session,
    warm_up,
)

FIRST_TOPICS = ["Bugs and testing", "Meetings"]
FIRST_UNIT = "A2-T-01"
FIRST_TITLE = "Past Simple: regular and irregular"
TENSE_PLAN = {
    "kind": "tense",
    "minutes": 2,
    "unit_id": FIRST_UNIT,
    "title": FIRST_TITLE,
    "level": "A2",
    "number": 1,
    "unit_step": 1,
    "step_key": "concept",
}
PRACTICE_PLAN = {
    "kind": "practice",
    "minutes": 4,
    "set_id": "A2",
    "set_kind": "level",
    "level": "A2",
    "questions": 7,
}
WARM_UP_PLAN = {"kind": "warm_up", "minutes": 4, "count": 10, "due": 0, "fresh": 10, "topics": FIRST_TOPICS}


def today(client: TestClient) -> dict[str, Any]:
    response = client.get("/api/study/today")
    assert response.status_code == 200, response.text
    return dict(response.json())


def statuses(db: Session) -> list[str]:
    return list(db.scalars(text("SELECT status FROM study_sessions ORDER BY started_at, created_at")))


def retire(db: Session, table: str) -> None:
    db.execute(update(sa_table(table, column("status"))).values(status="retired"))
    db.commit()


def tense_step(position: int, status: str = "pending", done: int = 0, **changes: Any) -> dict[str, Any]:
    step = {
        "position": position,
        "kind": "tense",
        "status": status,
        "minutes": 2,
        "total": 1,
        "done": done,
        "unit_id": FIRST_UNIT,
        "title": FIRST_TITLE,
        "unit_step": 1,
        "step_key": "concept",
    }
    return step | changes


def practice_step(position: int, **changes: Any) -> dict[str, Any]:
    step = {
        "position": position,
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
    return step | changes


def test_t4_ac01_2_ac01_3_first_night_plans_10_new_a2_words_then_the_first_unit(learner: TestClient) -> None:
    data = today(learner)

    assert data["study_day"] == "2026-11-28"
    assert data["plan"] == {"minutes": 10, "steps": [WARM_UP_PLAN, TENSE_PLAN, PRACTICE_PLAN]}
    assert (data["active"], data["finished"], data["catch_up"]) == (None, None, None)
    assert data["habit"] == {
        "streak_days": 0,
        "week_done": 0,
        "strip": [False] * 14,
        "freezes": 0,
        "next_freeze_in": 5,
        "frozen": [False] * 14,
    }


def test_ac01_3_today_never_writes(learner: TestClient, db: Session) -> None:
    today(learner)

    assert db.scalar(text("SELECT count(*) FROM srs_cards")) == 0


@pytest.mark.usefixtures("no_practice_sets")
def test_ac01_3_without_words_the_plan_is_the_tense_step_alone(learner: TestClient, db: Session) -> None:
    retire(db, "content_words")

    plan = today(learner)["plan"]
    session = start_session(learner)

    assert plan == {"minutes": 2, "steps": [TENSE_PLAN]}
    assert session["steps"] == [tense_step(1)]
    assert (session["current"], session["minutes_left"]) == (1, 2)


def test_ac01_3_without_tense_units_the_plan_is_the_warm_up_alone(learner: TestClient, db: Session) -> None:
    retire(db, "content_units")

    assert today(learner)["plan"] == {"minutes": 4, "steps": [WARM_UP_PLAN]}
    assert [step["kind"] for step in start_session(learner)["steps"]] == ["warm_up"]


@pytest.mark.usefixtures("no_practice_sets")
def test_ac01_3_nothing_to_study_gives_an_empty_plan_and_409(learner: TestClient, db: Session) -> None:
    retire(db, "content_words")
    retire(db, "content_units")

    assert today(learner)["plan"] == {"minutes": 0, "steps": []}
    response = learner.post("/api/study/sessions", json={})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "nothing_to_study"
    assert statuses(db) == []


def test_ac01_3_due_cards_only(learner: TestClient, evening: FixedClock, db: Session) -> None:
    finish_session(learner)
    db.execute(
        text("UPDATE content_words SET status = 'retired' WHERE id NOT IN (SELECT item_id FROM srs_cards)")
    )
    db.commit()
    evening.advance(timedelta(days=2))

    step = today(learner)["plan"]["steps"][0]

    assert (step["count"], step["due"], step["fresh"]) == (10, 10, 0)


def test_ac01_1_a_new_session_copies_session_minutes(learner: TestClient) -> None:
    assert learner.patch("/api/me/settings", json={"session_minutes": 20}).status_code == 200

    session = start_session(learner)

    assert session["minutes"] == 20
    assert session["status"] == "active"
    assert session["current"] == 1
    assert session["minutes_left"] == 10
    assert session["steps"] == [
        {"position": 1, "kind": "warm_up", "status": "pending", "minutes": 4, "total": 10, "done": 0},
        tense_step(2),
        practice_step(3),
    ]
    assert session["summary"] is None


def test_t1_ac01_8_active_session_is_resumed_by_today_and_a_second_start(learner: TestClient) -> None:
    session = start_session(learner)
    cards = warm_up(learner, session["id"])["cards"]
    rate(learner, session["id"], cards[0]["id"], "good")
    rate(learner, session["id"], cards[1]["id"], "good")

    again = start_session(learner, status=200)
    active = today(learner)["active"]

    assert again["id"] == session["id"]
    assert active["id"] == session["id"]
    assert active["steps"][0]["done"] == 2
    assert active["minutes_left"] == 9
    assert [card["id"] for card in warm_up(learner, session["id"])["cards"]] == [c["id"] for c in cards[2:]]


def test_t1_ac01_8_session_expires_at_the_next_4am(
    learner: TestClient, evening: FixedClock, db: Session
) -> None:
    session = start_session(learner)
    evening.advance(timedelta(hours=6, minutes=29))
    assert today(learner)["active"]["id"] == session["id"]

    evening.advance(timedelta(minutes=1))

    assert today(learner)["active"] is None
    assert learner.get(f"/api/study/sessions/{session['id']}/warm-up").status_code == 409
    fresh = start_session(learner)
    assert fresh["id"] != session["id"]
    assert fresh["study_day"] == "2026-11-29"
    assert statuses(db) == ["expired", "active"]


def test_t1_restart_discards_and_plans_again(learner: TestClient, db: Session) -> None:
    session = start_session(learner)
    first = warm_up(learner, session["id"])["cards"][0]
    rate(learner, session["id"], first["id"], "good")

    restarted = start_session(learner, restart=True)

    assert restarted["id"] != session["id"]
    assert restarted["steps"][0]["total"] == 9
    assert statuses(db) == ["discarded", "active"]


def test_br17_a_start_that_loses_the_race_returns_the_winner(
    learner: TestClient, container: Container, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_insert = study._insert_session
    winners: list[SessionOut] = []

    def racing_insert(
        db: Session,
        learner_: study.Learner,
        steps: list[StoredStep],
        path: tenses.LearnerPath,
        shelf: practice.Shelf,
        kind: SessionKind,
        now: datetime,
    ) -> SessionOut:
        with container.session_factory() as other:
            winners.append(real_insert(other, learner_, steps, path, shelf, kind, now))
        return real_insert(db, learner_, steps, path, shelf, kind, now)

    monkeypatch.setattr(study, "_insert_session", racing_insert)

    response = learner.post("/api/study/sessions", json={})

    assert response.status_code == 200
    assert response.json()["id"] == str(winners[0].id)


def test_br17_concurrent_first_starts_give_one_session(
    app: FastAPI, learner: TestClient, db: Session
) -> None:
    tabs = [TestClient(app, headers={"Origin": ORIGIN}, cookies=dict(learner.cookies)) for _ in range(4)]
    barrier = threading.Barrier(len(tabs))

    def press_start(tab: TestClient) -> tuple[int, str]:
        barrier.wait()
        response = tab.post("/api/study/sessions", json={})
        return response.status_code, response.json().get("id", "")

    with ThreadPoolExecutor(len(tabs)) as pool:
        results = list(pool.map(press_start, tabs))

    assert sorted(status for status, _ in results) == [200, 200, 200, 201]
    assert len({session_id for _, session_id in results}) == 1
    assert statuses(db) == ["active"]


def test_br17_one_active_session_per_learner(learner: TestClient, db: Session) -> None:
    start_session(learner)
    start_session(learner, status=200)
    start_session(learner, restart=True)

    assert statuses(db).count("active") == 1


def error(response: Any) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


@pytest.mark.usefixtures("no_practice_sets")
def test_ac01_5_complete_checks_order_and_progress(learner: TestClient) -> None:
    session = start_session(learner)

    not_finished = complete(learner, session["id"])
    out_of_order = complete(learner, session["id"], position=2)
    rate_all(learner, session["id"])
    warm_up_done = complete(learner, session["id"])
    tense_not_done = complete(learner, session["id"], position=2)
    ack(learner, FIRST_UNIT, 1)
    done = complete(learner, session["id"], position=2)
    repeat = complete(learner, session["id"], position=2)

    assert error(not_finished) == (409, "step_not_finished")
    assert error(out_of_order) == (409, "step_out_of_order")
    assert (warm_up_done.json()["status"], warm_up_done.json()["current"]) == ("active", 2)
    assert warm_up_done.json()["minutes_left"] == 2
    assert error(tense_not_done) == (409, "step_not_finished")
    assert done.status_code == repeat.status_code == 200
    assert done.json()["status"] == "finished"
    assert done.json()["current"] is None
    assert done.json()["steps"][1] == tense_step(2, status="done", done=1)
    assert repeat.json() == done.json()


@pytest.mark.usefixtures("no_practice_sets")
def test_ac01_5_a_unit_step_done_in_learn_first_completes_at_once(learner: TestClient, db: Session) -> None:
    retire(db, "content_words")
    session = start_session(learner)
    ack(learner, FIRST_UNIT, 1)

    done = complete(learner, session["id"])

    assert done.status_code == 200
    assert done.json()["summary"]["tense"] == {
        "unit_id": FIRST_UNIT,
        "title": FIRST_TITLE,
        "unit_step": 1,
        "step_key": "concept",
        "practice": None,
        "unit_done": False,
        "opened": None,
    }
    assert (done.json()["summary"]["right"], done.json()["summary"]["total"]) == (0, 0)
    assert (done.json()["summary"]["topics"], done.json()["summary"]["misses"]) == ([], [])


@pytest.mark.usefixtures("no_practice_sets")
@pytest.mark.parametrize(
    ("right", "passed", "opened"),
    [(1, False, None), (3, True, {"id": "A2-T-02", "title": "Past Continuous"})],
)
def test_ac01_5_a_finished_run_of_any_outcome_completes_the_practice_step(
    learner: TestClient, db: Session, right: int, passed: bool, opened: dict[str, str] | None
) -> None:
    retire(db, "content_words")
    ack(learner, FIRST_UNIT, 1)
    ack(learner, FIRST_UNIT, 2)
    session = start_session(learner)
    practice_step = tense_step(1, minutes=3, total=3, unit_step=3, step_key="practice")

    early = complete(learner, session["id"])
    run_practice(learner, db, FIRST_UNIT, right=right)
    done = complete(learner, session["id"])

    assert session["steps"] == [practice_step]
    assert error(early) == (409, "step_not_finished")
    assert done.json()["steps"] == [practice_step | {"status": "done", "done": 3}]
    assert done.json()["summary"]["tense"]["practice"] == {"right": right, "total": 3, "passed": passed}
    assert done.json()["summary"]["tense"]["opened"] == opened


def practice_ready(client: TestClient, db: Session) -> None:
    retire(db, "content_words")
    ack(client, FIRST_UNIT, 1)
    ack(client, FIRST_UNIT, 2)


def retire_practice(db: Session) -> None:
    db.execute(
        text("UPDATE content_practice_items SET status = 'retired' WHERE id LIKE :unit"),
        {"unit": f"{FIRST_UNIT}-%"},
    )
    db.commit()


@pytest.mark.usefixtures("no_practice_sets")
def test_h1_a_practice_step_without_items_is_not_planned(learner: TestClient, db: Session) -> None:
    practice_ready(learner, db)
    retire_practice(db)

    assert today(learner)["plan"] == {"minutes": 0, "steps": []}
    assert error(learner.post("/api/study/sessions", json={})) == (409, "nothing_to_study")


@pytest.mark.usefixtures("no_practice_sets")
def test_h1_a_stored_practice_step_whose_items_were_retired_completes(
    learner: TestClient, db: Session
) -> None:
    practice_ready(learner, db)
    session = start_session(learner)
    retire_practice(db)

    done = complete(learner, session["id"])

    assert done.status_code == 200, done.text
    assert done.json()["status"] == "finished"


@pytest.mark.usefixtures("no_practice_sets")
def test_m3_a_run_finished_before_the_session_does_not_complete_the_practice_step(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    practice_ready(learner, db)
    run_practice(learner, db, FIRST_UNIT, right=1)
    evening.advance(timedelta(minutes=1))
    session = start_session(learner)
    practice_step = tense_step(1, minutes=3, total=3, unit_step=3, step_key="practice")

    early = complete(learner, session["id"])
    run_practice(learner, db, FIRST_UNIT, right=2)
    done = complete(learner, session["id"])

    assert session["steps"] == [practice_step]
    assert error(early) == (409, "step_not_finished")
    assert done.json()["steps"] == [practice_step | {"status": "done", "done": 3}]
    assert done.json()["summary"]["tense"]["practice"] == {"right": 2, "total": 3, "passed": False}


@pytest.mark.usefixtures("no_practice_sets")
def test_m3_a_unit_that_already_passed_completes_its_practice_step_at_once(
    learner: TestClient, db: Session
) -> None:
    practice_ready(learner, db)
    session = start_session(learner)
    run_practice(learner, db, FIRST_UNIT)
    db.execute(
        text(
            "UPDATE practice_runs SET finished_at = finished_at - interval '1 hour',"
            " started_at = started_at - interval '1 hour'"
        )
    )
    db.commit()

    active = today(learner)["active"]
    done = complete(learner, session["id"])

    assert (active["steps"][0]["done"], active["steps"][0]["total"]) == (3, 3)
    assert done.status_code == 200, done.text


@pytest.mark.usefixtures("no_practice_sets")
def test_m3_the_summary_keeps_the_run_of_the_session(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    practice_ready(learner, db)
    session = start_session(learner)
    run_practice(learner, db, FIRST_UNIT, right=1)
    complete(learner, session["id"])
    evening.advance(timedelta(minutes=5))
    run_practice(learner, db, FIRST_UNIT)

    finished = today(learner)["finished"]

    assert finished["id"] == session["id"]
    assert finished["summary"]["tense"]["practice"] == {"right": 1, "total": 3, "passed": False}


def test_ac01_2_a_stored_spec003_warm_up_session_still_loads(learner: TestClient, db: Session) -> None:
    session = start_session(learner)
    db.execute(text("UPDATE study_sessions SET steps = jsonb_build_array(steps -> 0)"))
    db.commit()

    active = today(learner)["active"]
    rate_all(learner, session["id"])
    done = complete(learner, session["id"]).json()

    assert [step["kind"] for step in active["steps"]] == ["warm_up"]
    assert (done["status"], done["summary"]["tense"]) == ("finished", None)


@pytest.mark.usefixtures("no_practice_sets")
def test_ac01_4_summary_counts_right_topics_misses_and_tomorrow(
    learner: TestClient, evening: FixedClock
) -> None:
    session = start_session(learner)
    cards = warm_up(learner, session["id"])["cards"]
    for card in cards:
        rate(learner, session["id"], card["id"], "again" if card is cards[0] else "good")
    rate(learner, session["id"], cards[0]["id"], "good")
    complete(learner, session["id"])
    ack(learner, FIRST_UNIT, 1)
    evening.advance(timedelta(minutes=2, seconds=30))

    summary = complete(learner, session["id"], position=2).json()["summary"]

    assert summary == {
        "minutes_spent": 3,
        "right": 9,
        "total": 10,
        "topics": [
            {"name": "Bugs and testing", "right": 7, "total": 8, "next_review_days": 1, "strength": 1},
            {"name": "Meetings", "right": 2, "total": 2, "next_review_days": 2, "strength": 2},
        ],
        "misses": [
            {"term": cards[0]["term"], "meaning_vi": cards[0]["meaning_vi"], "example": cards[0]["example"]}
        ],
        "tomorrow_due": 1,
        "tense": {
            "unit_id": FIRST_UNIT,
            "title": FIRST_TITLE,
            "unit_step": 1,
            "step_key": "concept",
            "practice": None,
            "unit_done": False,
            "opened": None,
        },
        "practice": None,
        "freeze_earned": False,
    }


@pytest.mark.usefixtures("no_practice_sets")
def test_ac01_4_minutes_spent_is_null_above_an_hour(learner: TestClient, evening: FixedClock) -> None:
    session = start_session(learner)
    rate_all(learner, session["id"])
    complete(learner, session["id"])
    ack(learner, FIRST_UNIT, 1)
    evening.advance(timedelta(minutes=61))

    assert complete(learner, session["id"], position=2).json()["summary"]["minutes_spent"] is None


def test_ac01_8_br19_a_finished_session_counts_for_the_habit(learner: TestClient) -> None:
    finished = finish_session(learner)

    data = today(learner)

    assert data["finished"]["id"] == finished["id"]
    assert data["active"] is None
    assert data["plan"] == {"minutes": 0, "steps": []}
    assert data["catch_up"] is None
    assert data["habit"] == {
        "streak_days": 1,
        "week_done": 1,
        "strip": [False] * 13 + [True],
        "freezes": 0,
        "next_freeze_in": 4,
        "frozen": [False] * 14,
    }


def test_br17_one_planned_session_per_study_day(learner: TestClient) -> None:
    finish_session(learner)
    learner.patch("/api/me/settings", json={"new_phrases_per_day": 20})

    assert error(learner.post("/api/study/sessions", json={})) == (409, "nothing_to_study")
    assert error(learner.post("/api/study/sessions", json={"restart": True})) == (409, "nothing_to_study")


def test_br17_the_next_study_day_plans_a_new_session(learner: TestClient, evening: FixedClock) -> None:
    finished = finish_session(learner)
    evening.advance(timedelta(days=1))

    data = today(learner)
    session = start_session(learner)

    assert data["finished"] is None
    assert data["plan"]["steps"]
    assert session["id"] != finished["id"]


def test_ac04_3_new_card_cap_follows_the_setting(learner: TestClient) -> None:
    counts = {}
    for cap in (5, 10, 20):
        learner.patch("/api/me/settings", json={"new_phrases_per_day": cap})
        counts[cap] = today(learner)["plan"]["steps"][0]["fresh"]

    assert counts == {5: 5, 10: 10, 20: 20}


def test_ac04_3_br21_the_new_card_cap_is_per_study_day(learner: TestClient, evening: FixedClock) -> None:
    session = start_session(learner)
    rate_all(learner, session["id"])
    learner.patch("/api/me/settings", json={"new_phrases_per_day": 20})

    tonight = today(learner)["plan"]["steps"][0]
    evening.advance(timedelta(days=1))
    tomorrow = today(learner)["plan"]["steps"][0]

    assert (tonight["fresh"], tonight["due"]) == (10, 0)
    assert (tomorrow["fresh"], tomorrow["due"]) == (20, 0)


def test_br14_production_builds_cards_from_approved_words_only(
    container: Container, db: Session, evening: FixedClock
) -> None:
    db.execute(text("UPDATE content_words SET status = 'approved' WHERE id IN ('A2-W-T1-04', 'B1-W-T1-01')"))
    db.commit()
    sender = MemorySender()
    client = client_with(container, production(), evening, sender, base_url="https://testserver")
    onboard(client, db, sender)

    session = start_session(client)

    assert [card["item_id"] for card in warm_up(client, session["id"])["cards"]] == [
        "A2-W-T1-04",
        "B1-W-T1-01",
    ]


def test_br14_a_retired_word_leaves_the_queue(learner: TestClient, db: Session) -> None:
    session = start_session(learner)
    first = warm_up(learner, session["id"])["cards"][0]
    db.execute(text("UPDATE content_words SET status = 'retired' WHERE id = :id"), {"id": first["item_id"]})
    db.commit()

    data = warm_up(learner, session["id"])

    assert (data["total"], data["done"], len(data["cards"])) == (9, 0, 9)
    assert first["item_id"] not in {card["item_id"] for card in data["cards"]}


def test_nfr08_another_learner_s_session_is_404(
    learner: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    session = start_session(learner)
    card = warm_up(learner, session["id"])["cards"][0]
    onboard(other_client, db, sender, OTHER_EMAIL)
    path = f"/api/study/sessions/{session['id']}"

    responses = [
        other_client.get(f"{path}/warm-up"),
        rate(other_client, session["id"], card["id"], "good"),
        complete(other_client, session["id"]),
    ]

    assert [response.status_code for response in responses] == [404, 404, 404]
    assert today(other_client)["active"] is None


def test_study_needs_a_session(client: TestClient) -> None:
    assert client.get("/api/study/today").status_code == 401
    assert client.post("/api/study/sessions", json={}).status_code == 401
