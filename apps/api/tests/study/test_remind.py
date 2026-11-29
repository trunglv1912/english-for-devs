from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.modules.study import service as study
from app.modules.study.schemas import Plan
from tests.conftest import Counter
from tests.support import EMAIL, ORIGIN, OTHER_EMAIL, REMINDER_LINK_KEY, onboard, sign_in, start_session

REMIND_STATEMENTS = 16


def remind(container: Container, now: datetime) -> study.Reminded:
    with container.session_factory() as db:
        return study.remind(db, False, ORIGIN, REMINDER_LINK_KEY, now)


def outbox(db: Session) -> list[Any]:
    rows = list(db.execute(text("SELECT to_email, template, payload FROM email_outbox ORDER BY created_at")))
    db.rollback()
    return [row for row in rows if row.template == "email.reminder"]


def claims(db: Session) -> list[Any]:
    rows = list(db.execute(text("SELECT study_day, sent_at FROM study_reminders")))
    db.rollback()
    return rows


def local(hour: int, minute: int, zone_offset: timedelta = timedelta(hours=7)) -> datetime:
    return datetime(2026, 11, 28, hour, minute, tzinfo=UTC) - zone_offset


def test_ac01_7_t7_the_reminder_is_queued_once_inside_the_window(
    learner: TestClient, container: Container, db: Session, evening: FixedClock
) -> None:
    first = remind(container, evening.now())
    second = remind(container, evening.now() + timedelta(minutes=15))

    rows = outbox(db)
    assert (first, second) == (study.Reminded(1, 0), study.Reminded(0, 1))
    assert [(row.to_email, row.template) for row in rows] == [(EMAIL, "email.reminder")]
    assert rows[0].payload["lines"].split("\n") == [
        "Warm-up · 10 phrases",
        "Past Simple: regular and irregular · step 1",
        "7 practice questions",
    ]
    assert rows[0].payload["time"] == "21:00"
    assert rows[0].payload["link"] == f"{ORIGIN}/today/"
    assert rows[0].payload["stop_link"] == rows[0].payload["change_link"] + "&stop=1"
    assert [row.study_day.isoformat() for row in claims(db)] == ["2026-11-28"]


@pytest.mark.parametrize(
    ("hour", "minute", "sent"),
    [(20, 59, 0), (21, 0, 1), (22, 29, 1), (22, 30, 0), (23, 50, 0)],
)
def test_br35_d92_the_window_is_90_minutes_from_the_chosen_time(
    learner: TestClient, container: Container, db: Session, hour: int, minute: int, sent: int
) -> None:
    assert remind(container, local(hour, minute)).reminded == sent
    assert len(outbox(db)) == sent


def test_x7_br35_a_zone_offset_by_45_minutes(learner: TestClient, container: Container) -> None:
    learner.patch("/api/me/settings", json={"timezone": "Asia/Kathmandu"})
    offset = timedelta(hours=5, minutes=45)

    early = remind(container, local(20, 59, offset))
    on_time = remind(container, local(21, 0, offset))

    assert (early.reminded, on_time.reminded) == (0, 1)


@pytest.mark.parametrize(
    ("status", "kind"),
    [
        ("active", "full"),
        ("finished", "full"),
        ("discarded", "full"),
        ("expired", "full"),
        ("active", "quick"),
    ],
)
def test_t7_any_session_row_of_the_day_blocks_the_reminder(
    learner: TestClient, container: Container, db: Session, evening: FixedClock, status: str, kind: str
) -> None:
    start_session(learner)
    db.execute(
        text("UPDATE study_sessions SET status = :status, kind = :kind"), {"status": status, "kind": kind}
    )
    db.commit()

    assert remind(container, evening.now()) == study.Reminded(0, 1)
    assert (outbox(db), claims(db)) == ([], [])


@pytest.mark.usefixtures("no_practice_sets")
def test_br35_no_reminder_for_an_empty_plan(
    learner: TestClient, container: Container, db: Session, evening: FixedClock
) -> None:
    db.execute(text("UPDATE content_words SET status = 'retired'"))
    db.execute(text("UPDATE content_units SET status = 'retired'"))
    db.commit()

    assert remind(container, evening.now()) == study.Reminded(0, 1)
    assert (outbox(db), claims(db)) == ([], [])


def test_br35_no_reminder_when_off_in_grace_or_not_onboarded(
    learner: TestClient,
    other_client: TestClient,
    container: Container,
    db: Session,
    sender: MemorySender,
    evening: FixedClock,
) -> None:
    learner.patch("/api/me/settings", json={"reminder_time": None})
    sign_in(other_client, db, sender, OTHER_EMAIL)
    third = TestClient(other_client.app, headers={"Origin": ORIGIN})
    onboard(third, db, sender, "an.le@example.com")
    db.execute(
        text(
            "UPDATE users SET deletion_requested_at = now(), deletion_due_at = now() + interval '30 days'"
            " WHERE email = 'an.le@example.com'"
        )
    )
    db.commit()

    assert remind(container, evening.now()) == study.Reminded(0, 0)
    assert outbox(db) == []


def test_br35_the_next_study_day_reminds_again(
    learner: TestClient, container: Container, db: Session, evening: FixedClock
) -> None:
    remind(container, evening.now())

    assert remind(container, evening.now() + timedelta(days=1)).reminded == 1
    assert [row.study_day.isoformat() for row in claims(db)] == ["2026-11-29"]
    assert len(outbox(db)) == 2


def test_nfr02_two_runs_at_once_send_one_reminder(
    learner: TestClient, container: Container, db: Session, evening: FixedClock
) -> None:
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: remind(container, evening.now()), range(2)))

    assert sorted(result.reminded for result in results) == [0, 1]
    assert len(outbox(db)) == 1


def test_br35_learners_are_read_in_batches(
    learner: TestClient,
    other_client: TestClient,
    container: Container,
    db: Session,
    sender: MemorySender,
    evening: FixedClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    onboard(other_client, db, sender, OTHER_EMAIL)
    monkeypatch.setattr(study, "REMIND_BATCH", 1)

    assert remind(container, evening.now()) == study.Reminded(2, 0)
    assert sorted(row.to_email for row in outbox(db)) == sorted([EMAIL, OTHER_EMAIL])


def test_br35_one_failing_learner_does_not_stop_the_run(
    learner: TestClient,
    other_client: TestClient,
    container: Container,
    db: Session,
    sender: MemorySender,
    evening: FixedClock,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    onboard(other_client, db, sender, OTHER_EMAIL)
    failing = db.scalar(text("SELECT id FROM users WHERE email = :email"), {"email": EMAIL})
    db.rollback()
    plan = study.Tonight.plan

    def broken(tonight: study.Tonight, session: Session, learner: study.Learner) -> Plan:
        if learner.user_id == failing:
            raise RuntimeError(EMAIL)
        return plan(tonight, session, learner)

    monkeypatch.setattr(study.Tonight, "plan", broken)

    result = remind(container, evening.now())

    assert result == study.Reminded(reminded=1, skipped=1, failed=1)
    assert [row.to_email for row in outbox(db)] == [OTHER_EMAIL]
    assert len(claims(db)) == 1
    assert f"reminder failed user_id={failing} error=RuntimeError" in caplog.text
    assert EMAIL not in caplog.text


def test_nfr01_remind_runs_a_fixed_number_of_statements_per_learner(
    learner: TestClient,
    other_client: TestClient,
    container: Container,
    db: Session,
    sender: MemorySender,
    evening: FixedClock,
    statements: Counter,
) -> None:
    with statements() as one:
        remind(container, evening.now())
    db.execute(text("DELETE FROM study_reminders"))
    db.commit()
    onboard(other_client, db, sender, OTHER_EMAIL)

    with statements() as two:
        remind(container, evening.now())

    per_learner = len(two) - len(one)
    assert per_learner <= REMIND_STATEMENTS
    assert len(one) - per_learner <= 2
