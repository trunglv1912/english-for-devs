from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from tests.support import ack, rate, rate_all, sign_in, start_session, warm_up


def statuses(db: Session) -> list[str]:
    rows = list(db.scalars(text("SELECT status FROM study_sessions ORDER BY started_at, created_at")))
    db.rollback()
    return rows


def plan_step(client: TestClient) -> dict[str, Any]:
    return dict(client.get("/api/study/today").json()["plan"]["steps"][0])


def test_x7_moving_west_with_an_active_session_starts_tonight_s_session(
    learner: TestClient, evening: FixedClock, db: Session
) -> None:
    evening.current = datetime(2026, 11, 29, 3, 0, tzinfo=UTC)
    ahead = start_session(learner)
    learner.patch("/api/me/settings", json={"timezone": "America/New_York"})

    tonight = start_session(learner)

    assert (ahead["study_day"], tonight["study_day"]) == ("2026-11-29", "2026-11-28")
    assert statuses(db) == ["expired", "active"]
    assert db.scalar(text("SELECT count(*) FROM srs_cards")) == 10
    assert len(warm_up(learner, tonight["id"])["cards"]) == 10


def test_x7_br21_the_cap_counts_cards_introduced_on_a_later_study_day(
    learner: TestClient, evening: FixedClock, db: Session
) -> None:
    evening.current = datetime(2026, 11, 29, 3, 0, tzinfo=UTC)
    session = start_session(learner)
    rate_all(learner, session["id"])
    learner.patch("/api/me/settings", json={"timezone": "America/New_York"})

    tonight = start_session(learner)

    assert [step["kind"] for step in tonight["steps"]] == ["tense", "practice"]
    assert db.scalar(text("SELECT count(*) FROM srs_cards")) == 10


def test_br21_br25_carried_over_unrated_cards_come_before_new_ones(
    learner: TestClient, evening: FixedClock
) -> None:
    session = start_session(learner)
    for card in warm_up(learner, session["id"])["cards"][:3]:
        rate(learner, session["id"], card["id"], "good")
    evening.advance(timedelta(days=1))

    today = learner.get("/api/study/today").json()
    queue = [card["item_id"] for card in warm_up(learner, start_session(learner)["id"])["cards"]]

    step = today["plan"]["steps"][0]
    assert (step["count"], step["due"], step["fresh"], today["catch_up"]) == (17, 0, 17, None)
    carried = [f"A2-W-T1-0{index}" for index in range(4, 9)] + ["A2-W-T2-01", "A2-W-T2-02"]
    fresh = [f"A2-W-T2-0{index}" for index in range(3, 9)] + [f"B1-W-T1-0{index}" for index in range(1, 5)]
    assert queue == carried + fresh


def test_br21_carried_over_cards_use_the_room_before_new_ones(
    learner: TestClient, evening: FixedClock
) -> None:
    learner.patch("/api/me/settings", json={"new_phrases_per_day": 20})
    start_session(learner)
    evening.advance(timedelta(days=1))
    learner.patch("/api/me/settings", json={"new_phrases_per_day": 5})

    step = plan_step(learner)

    assert (step["count"], step["fresh"], step["due"]) == (25, 25, 0)


def test_t1_restart_with_nothing_left_keeps_the_active_session(learner: TestClient, db: Session) -> None:
    db.execute(text("UPDATE content_units SET status = 'retired'"))
    db.commit()
    session = start_session(learner)
    rate_all(learner, session["id"])

    restarted = start_session(learner, restart=True, status=200)

    assert restarted["id"] == session["id"]
    assert (restarted["status"], restarted["steps"][0]["done"], restarted["minutes_left"]) == (
        "active",
        10,
        0,
    )
    assert statuses(db) == ["active"]


def test_t1_m4_restart_with_no_new_cards_and_the_same_unit_step_keeps_the_session(
    learner: TestClient, db: Session
) -> None:
    session = start_session(learner)
    rate_all(learner, session["id"])

    restarted = start_session(learner, restart=True, status=200)

    assert restarted["id"] == session["id"]
    assert [step["kind"] for step in restarted["steps"]] == ["warm_up", "tense", "practice"]
    assert statuses(db) == ["active"]


def test_t1_m4_restart_after_the_unit_step_moved_plans_again(learner: TestClient, db: Session) -> None:
    session = start_session(learner)
    rate_all(learner, session["id"])
    ack(learner, "A2-T-01", 1)

    restarted = start_session(learner, restart=True)

    assert restarted["id"] != session["id"]
    assert [(step["kind"], step.get("unit_step")) for step in restarted["steps"]] == [
        ("tense", 2),
        ("practice", None),
    ]
    assert statuses(db) == ["discarded", "active"]


def test_spec003_study_needs_a_finished_onboarding(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    sign_in(client, db, sender)

    responses = [client.get("/api/study/today"), client.post("/api/study/sessions", json={})]

    assert [response.status_code for response in responses] == [403, 403]
    assert {response.json()["error"]["code"] for response in responses} == {"onboarding_required"}
