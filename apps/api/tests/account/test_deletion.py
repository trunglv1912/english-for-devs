import argparse
import dataclasses
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy import table as sa_table
from sqlalchemy.orm import Session

from app import cli
from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.config import Settings
from app.core.container import Container
from app.modules.account import service as account
from tests.support import (
    EMAIL,
    OTHER_EMAIL,
    BrokenSender,
    allowlist,
    finish_onboarding,
    last_token,
    rate_all,
    request_link,
    run_practice,
    sign_in,
    start_session,
)

Purge = Callable[[], dict[str, int]]


def request_deletion(client: TestClient, sender: MemorySender) -> str:
    assert client.post("/api/me/deletion").status_code == 202
    assert sender.sent[-1].subject == "Confirm account deletion"
    assert "/account/delete/?t=" in sender.sent[-1].text
    return last_token(sender)


def confirm_deletion(client: TestClient, token: str) -> dict[str, str]:
    response = client.post("/api/me/deletion/confirm", json={"token": token})
    assert response.status_code == 200, response.text
    return dict(response.json())


@pytest.fixture
def purge(container: Container, clock: FixedClock, sender: MemorySender) -> Purge:
    worker = dataclasses.replace(container, clock=clock, sender=sender)
    return lambda: cli.purge(worker, argparse.Namespace())


def user_id(db: Session) -> object:
    return db.scalar(text("SELECT id FROM users WHERE email = :email"), {"email": EMAIL})


def test_ac10_11_request_alone_changes_nothing(learner: TestClient, sender: MemorySender) -> None:
    request_deletion(learner, sender)

    assert learner.get("/api/me").json()["deletion"] is None


def test_ac10_11_confirm_starts_30_day_grace_and_ends_sessions(
    learner: TestClient, other_client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    token = request_deletion(learner, sender)

    state = confirm_deletion(other_client, token)

    assert datetime.fromisoformat(state["due_at"]) == clock.now() + timedelta(days=30)
    assert learner.get("/api/me").status_code == 401
    assert db.scalar(text("SELECT count(*) FROM sessions")) == 0
    assert other_client.post("/api/me/deletion/confirm", json={"token": token}).status_code == 410


def test_ac10_13_s5_signed_in_during_grace_sees_deletion_and_can_cancel(
    learner: TestClient, db: Session, sender: MemorySender
) -> None:
    confirm_deletion(learner, request_deletion(learner, sender))
    sign_in(learner, db, sender)

    assert learner.get("/api/me").json()["deletion"] is not None
    assert learner.delete("/api/me/deletion").status_code == 204
    assert learner.get("/api/me").json()["deletion"] is None


def test_ac10_13_reminder_is_sent_once_7_days_before(
    learner: TestClient, sender: MemorySender, settings: Settings, clock: FixedClock, purge: Purge
) -> None:
    clock.current = datetime(2026, 11, 1, 3, 0, tzinfo=UTC)
    confirm_deletion(learner, request_deletion(learner, sender))

    clock.advance(timedelta(days=22))
    assert purge() == {"reminded": 0, "purged": 0, "outbox_sent": 0}
    clock.advance(timedelta(days=1))
    assert purge() == {"reminded": 1, "purged": 0, "outbox_sent": 1}
    assert purge() == {"reminded": 0, "purged": 0, "outbox_sent": 0}

    reminder = sender.sent[-1]
    assert (reminder.to, reminder.subject) == (EMAIL, "Your account will be deleted Dec 1")
    assert "7 days left" in reminder.text
    assert f"Keep my account: {settings.origin}/settings/" in reminder.text


def reminded_at(db: Session) -> object:
    db.expire_all()
    return db.scalar(text("SELECT deletion_reminded_at FROM users"))


def test_ac10_13_reminder_survives_a_mail_outage(
    learner: TestClient,
    db: Session,
    container: Container,
    sender: MemorySender,
    clock: FixedClock,
    purge: Purge,
) -> None:
    confirm_deletion(learner, request_deletion(learner, sender))
    clock.advance(timedelta(days=23))
    outage = dataclasses.replace(container, clock=clock, sender=BrokenSender())

    assert cli.purge(outage, argparse.Namespace()) == {"reminded": 1, "purged": 0, "outbox_sent": 0}
    assert reminded_at(db) is None

    clock.advance(timedelta(days=1))
    assert purge() == {"reminded": 1, "purged": 0, "outbox_sent": 1}
    assert "6 days left" in sender.sent[-1].text
    assert purge() == {"reminded": 0, "purged": 0, "outbox_sent": 0}
    assert reminded_at(db) is not None
    query = text("SELECT status FROM email_outbox WHERE template = 'email.deletionReminder'")
    assert db.scalars(query).all() == ["sent"]


def test_ac10_13_reminder_states_the_days_actually_left(
    learner: TestClient, sender: MemorySender, clock: FixedClock, purge: Purge
) -> None:
    confirm_deletion(learner, request_deletion(learner, sender))
    clock.advance(timedelta(days=29, hours=1))

    assert purge()["outbox_sent"] == 1
    assert "1 day left" in sender.sent[-1].text
    assert "7 days" not in sender.sent[-1].text


@pytest.mark.usefixtures("seeded")
def test_a12_purge_deletes_everything_and_same_email_is_a_new_user(
    learner: TestClient,
    other_client: TestClient,
    db: Session,
    sender: MemorySender,
    clock: FixedClock,
    purge: Purge,
) -> None:
    learner.post("/api/me/teachers", json={"name": "Lan Pham", "email": "lan.pham@example.com"})
    finish_onboarding(learner)
    session = start_session(learner)
    rate_all(learner, session["id"])
    run_practice(learner, db, "A2-T-01", right=2)
    old_id = user_id(db)
    confirm_deletion(learner, request_deletion(learner, sender))
    clock.advance(timedelta(days=30))

    assert purge()["purged"] == 1
    owned = (
        *("users", "user_settings", "teachers", "sessions", "study_sessions", "srs_cards", "srs_reviews"),
        *("unit_progress", "practice_runs", "practice_attempts"),
    )
    for name in (*owned, "login_tokens", "email_outbox"):
        assert db.scalar(select(func.count()).select_from(sa_table(name))) == 0

    request_link(other_client)
    assert sender.sent[-1].subject == "Your sign-in link"
    assert sign_in(other_client, db, sender) == "onboarding"
    assert user_id(db) not in (None, old_id)
    assert other_client.get("/api/me/teachers").json() == []


def test_a12_nfr05_purge_keeps_other_people_s_mail_and_links(
    learner: TestClient,
    other_client: TestClient,
    db: Session,
    sender: MemorySender,
    clock: FixedClock,
    purge: Purge,
) -> None:
    confirm_deletion(learner, request_deletion(learner, sender))
    clock.advance(timedelta(days=30))
    sign_in(other_client, db, sender, OTHER_EMAIL)

    assert purge()["purged"] == 1
    assert db.scalars(text("SELECT email FROM login_tokens")).all() == [OTHER_EMAIL]
    assert db.scalars(text("SELECT to_email FROM email_outbox")).all() == [OTHER_EMAIL]
    assert set(db.scalars(text("SELECT email FROM allowlist"))) == {EMAIL, OTHER_EMAIL}


def test_ac10_13_cancelled_deletion_is_never_purged(
    learner: TestClient, db: Session, sender: MemorySender, clock: FixedClock, purge: Purge
) -> None:
    confirm_deletion(learner, request_deletion(learner, sender))
    sign_in(learner, db, sender)
    learner.delete("/api/me/deletion")
    clock.advance(timedelta(days=31))

    assert purge() == {"reminded": 0, "purged": 0, "outbox_sent": 0}


def test_ac10_11_second_confirmation_keeps_the_due_date_and_reminder(
    learner: TestClient, db: Session, sender: MemorySender, clock: FixedClock, purge: Purge
) -> None:
    first = confirm_deletion(learner, request_deletion(learner, sender))
    clock.advance(timedelta(days=23))
    assert purge()["reminded"] == 1
    sign_in(learner, db, sender)

    second = confirm_deletion(learner, request_deletion(learner, sender))

    assert second == first
    assert purge() == {"reminded": 0, "purged": 0, "outbox_sent": 0}


def preview_deletion(client: TestClient, token: str) -> tuple[int, dict[str, object]]:
    response = client.post("/api/me/deletion/confirm/preview", json={"token": token})
    return response.status_code, response.json()


def test_a1_ac10_11_deletion_preview_shows_the_account_and_never_consumes(
    learner: TestClient, other_client: TestClient, sender: MemorySender
) -> None:
    token = request_deletion(learner, sender)

    for _ in range(2):
        assert preview_deletion(other_client, token) == (200, {"email": EMAIL, "state": "valid"})
    assert learner.get("/api/me").json()["deletion"] is None
    confirm_deletion(other_client, token)


def test_a3_ac10_11_dead_deletion_link_is_link_invalid(
    learner: TestClient, other_client: TestClient, sender: MemorySender, clock: FixedClock
) -> None:
    used = request_deletion(learner, sender)
    expired = request_deletion(learner, sender)
    confirm_deletion(other_client, used)
    clock.advance(timedelta(minutes=16))
    invalid = {"error": {"code": "link_invalid", "message": "link expired, used or unknown"}, "email": EMAIL}

    assert preview_deletion(other_client, used) == (410, invalid)
    assert preview_deletion(other_client, expired) == (410, invalid)
    assert preview_deletion(other_client, "unknown-token") == (410, {**invalid, "email": None})


def test_sign_in_token_has_no_deletion_preview(client: TestClient, db: Session, sender: MemorySender) -> None:
    allowlist(db)
    request_link(client)

    assert preview_deletion(client, last_token(sender))[0] == 410


def test_deletion_token_cannot_sign_in(learner: TestClient, sender: MemorySender) -> None:
    token = request_deletion(learner, sender)

    assert learner.post("/api/auth/confirm", json={"token": token}).status_code == 410
    assert learner.post("/api/auth/confirm/preview", json={"token": token}).status_code == 410


def test_deletion_request_needs_a_session(client: TestClient) -> None:
    assert client.post("/api/me/deletion").status_code == 401


@pytest.mark.parametrize(
    ("moment", "expected"),
    [
        (datetime(2026, 12, 1, 1, 0, tzinfo=UTC), "Dec 1"),
        (datetime(2026, 12, 31, 18, 0, tzinfo=UTC), "Jan 1, 2027"),
    ],
)
def test_ux_reminder_dates_follow_the_writing_rules(moment: datetime, expected: str) -> None:
    now = datetime(2026, 11, 24, tzinfo=UTC)

    assert account.short_date(moment, "Asia/Ho_Chi_Minh", now) == expected
