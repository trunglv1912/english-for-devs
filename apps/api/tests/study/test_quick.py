from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock
from tests.support import complete, finish_session, rate_all

STUDY_DAY = date(2026, 11, 28)


def start(client: TestClient, kind: str, restart: bool = False, status: int = 201) -> dict[str, Any]:
    response = client.post("/api/study/sessions", json={"kind": kind, "restart": restart})
    assert response.status_code == status, response.text
    return dict(response.json())


def today(client: TestClient) -> dict[str, Any]:
    return dict(client.get("/api/study/today").json())


def cards(db: Session) -> int:
    count = db.scalar(text("SELECT count(*) FROM srs_cards"))
    db.rollback()
    return int(count or 0)


def finish_quick(client: TestClient) -> dict[str, Any]:
    session = start(client, "quick")
    rate_all(client, session["id"])
    return dict(complete(client, session["id"], 1).json())


def seed_days(db: Session, offsets: list[int], kind: str = "full") -> None:
    user_id = db.scalar(text("SELECT id FROM users"))
    for offset in offsets:
        db.execute(
            text(
                "INSERT INTO study_sessions (user_id, study_day, kind, minutes, status, steps, started_at,"
                " finished_at) VALUES (:user, :day, :kind, 10, 'finished', '[]', now(), now())"
            ),
            {"user": user_id, "day": STUDY_DAY - timedelta(days=offset), "kind": kind},
        )
    db.commit()


def test_t5_today_offers_quick_5_beside_a_longer_plan(learner: TestClient) -> None:
    data = today(learner)

    assert data["quick"] == {"cards": 10, "minutes": 4}
    assert len(data["plan"]["steps"]) == 3


def test_t5_br36_a_quick_session_is_one_warm_up_step_of_at_most_10_cards(
    learner: TestClient, db: Session
) -> None:
    learner.patch("/api/me/settings", json={"new_phrases_per_day": 20})

    session = start(learner, "quick")

    assert (session["kind"], [step["kind"] for step in session["steps"]]) == ("quick", ["warm_up"])
    assert (session["steps"][0]["total"], cards(db)) == (10, 10)
    assert today(learner)["quick"] is None


def test_br36_due_cards_come_first_and_new_ones_fill_the_rest(
    learner: TestClient, db: Session, evening: FixedClock
) -> None:
    finish_session(learner)
    evening.advance(timedelta(days=1))
    learner.patch("/api/me/settings", json={"new_phrases_per_day": 20})
    db.execute(
        text(
            "UPDATE srs_cards SET due_at = :now - interval '1 day'"
            " WHERE id IN (SELECT id FROM srs_cards ORDER BY id LIMIT 3)"
        ),
        {"now": evening.current},
    )
    db.commit()
    due_query = text("SELECT id::text FROM srs_cards WHERE due_at < :now")
    due = set(db.scalars(due_query, {"now": evening.current}))
    db.rollback()

    session = start(learner, "quick")
    stored = db.scalar(text("SELECT steps FROM study_sessions WHERE id = :id"), {"id": session["id"]})
    db.rollback()

    assert set(stored[0]["card_ids"][:3]) == due
    assert (session["steps"][0]["total"], cards(db)) == (10, 17)


def test_br36_br21_quick_respects_the_daily_cap(learner: TestClient, db: Session) -> None:
    learner.patch("/api/me/settings", json={"new_phrases_per_day": 5})

    session = start(learner, "quick")

    assert (session["steps"][0]["total"], cards(db)) == (5, 5)


def test_t5_br19_a_quick_session_counts_the_day_as_light(learner: TestClient) -> None:
    done = finish_quick(learner)

    data = today(learner)

    assert (done["status"], done["kind"], done["summary"]["freeze_earned"]) == ("finished", "quick", False)
    assert (data["finished"]["kind"], data["habit"]["streak_days"], data["habit"]["next_freeze_in"]) == (
        "quick",
        1,
        5,
    )
    assert (data["quick"], data["welcome"], data["plan"]["steps"]) == (None, None, [])


def test_d88_no_full_session_after_a_finished_quick_one(learner: TestClient) -> None:
    finish_quick(learner)

    full = learner.post("/api/study/sessions", json={})
    again = learner.post("/api/study/sessions", json={"kind": "quick", "restart": True})

    assert [response.json()["error"]["code"] for response in (full, again)] == ["nothing_to_study"] * 2


def test_t1_d43_restart_may_switch_the_kind(learner: TestClient, db: Session) -> None:
    full = start(learner, "full")
    kept = start(learner, "quick", status=200)
    quick = start(learner, "quick", restart=True)
    back = start(learner, "full", restart=True)

    statuses = list(db.execute(text("SELECT kind, status FROM study_sessions ORDER BY created_at")))
    assert (kept["id"], kept["kind"]) == (full["id"], "full")
    assert (quick["kind"], back["kind"]) == ("quick", "full")
    assert [tuple(row) for row in statuses] == [
        ("full", "discarded"),
        ("quick", "discarded"),
        ("full", "active"),
    ]


@pytest.mark.usefixtures("no_practice_sets")
def test_t5_no_offer_when_the_plan_is_already_a_short_warm_up(learner: TestClient, db: Session) -> None:
    db.execute(text("UPDATE content_units SET status = 'retired'"))
    db.commit()

    data = today(learner)

    assert ([step["kind"] for step in data["plan"]["steps"]], data["quick"]) == (["warm_up"], None)


def test_t5_no_offer_and_409_without_a_card(learner: TestClient, db: Session) -> None:
    db.execute(text("UPDATE content_words SET status = 'retired'"))
    db.commit()

    response = learner.post("/api/study/sessions", json={"kind": "quick"})

    assert today(learner)["quick"] is None
    assert (response.status_code, response.json()["error"]["code"]) == (409, "nothing_to_study")


def test_t5_no_offer_while_a_session_is_active(learner: TestClient) -> None:
    start(learner, "full")

    assert today(learner)["quick"] is None


def test_422_for_an_unknown_kind(learner: TestClient) -> None:
    response = learner.post("/api/study/sessions", json={"kind": "long"})

    assert (response.status_code, response.json()["error"]["code"]) == (422, "invalid_request")


def test_ac01_8_br34_the_fifth_full_day_earns_a_freeze_on_the_summary(
    learner: TestClient, db: Session
) -> None:
    seed_days(db, [4, 3, 2, 1])

    done = finish_session(learner)
    data = today(learner)

    assert done["summary"]["freeze_earned"] is True
    assert (data["habit"]["streak_days"], data["habit"]["freezes"], data["habit"]["next_freeze_in"]) == (
        5,
        1,
        5,
    )
    assert data["finished"]["summary"]["freeze_earned"] is True


def test_t2_welcome_back_after_a_frozen_day(learner: TestClient, db: Session) -> None:
    seed_days(db, [6, 5, 4, 3, 2])

    data = today(learner)

    assert data["welcome"] == {"kind": "freeze_kept", "streak_days": 5, "missed_days": 1}
    assert data["habit"]["frozen"][-2:] == [True, False]
    assert data["habit"]["freezes"] == 0


def test_t2_welcome_back_with_a_new_streak_then_gone_once_tonight_is_done(
    learner: TestClient, db: Session
) -> None:
    seed_days(db, [9, 8], kind="quick")

    before = today(learner)
    finish_quick(learner)

    assert before["welcome"] == {"kind": "new_streak", "streak_days": 0, "missed_days": 7}
    assert today(learner)["welcome"] is None
