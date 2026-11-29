import logging
import uuid
from datetime import timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.config import Settings
from app.core.container import Container
from app.core.security import sign_link
from app.modules.account import service as account
from app.modules.auth import service as auth
from tests.conftest import client_with
from tests.support import EMAIL, ORIGIN, OTHER_EMAIL, REMINDER_LINK_KEY, request_link, sign_in

READ = "/api/account/reminder-link/read"
CHANGE = "/api/account/reminder-link/change"
OPTIONS = ["20:30", "21:00", "21:30"]
INVALID = {"error": {"code": "reminder_link_invalid", "message": "this reminder link no longer works"}}


def user_id(db: Session, email: str = EMAIL) -> uuid.UUID:
    found = db.scalar(text("SELECT id FROM users WHERE email = :email"), {"email": email})
    db.rollback()
    assert isinstance(found, uuid.UUID)
    return found


def token_for(db: Session, clock: FixedClock, email: str = EMAIL) -> str:
    link = account.reminder_links(REMINDER_LINK_KEY, ORIGIN, user_id(db, email), clock.now()).change
    return link.split("?t=", 1)[1]


def reminder_time(db: Session, email: str = EMAIL) -> Any:
    found = db.scalar(
        text("SELECT reminder_time FROM user_settings JOIN users ON users.id = user_id WHERE email = :email"),
        {"email": email},
    )
    db.rollback()
    return found


@pytest.fixture
def anonymous(app: FastAPI) -> TestClient:
    return TestClient(app, headers={"Origin": ORIGIN})


@pytest.fixture
def token(client: TestClient, db: Session, sender: MemorySender, clock: FixedClock) -> str:
    sign_in(client, db, sender)
    return token_for(db, clock)


def test_t8_br37_a_link_reads_the_time_without_a_session(anonymous: TestClient, token: str) -> None:
    response = anonymous.post(READ, json={"token": token})

    assert response.status_code == 200
    assert response.json() == {"reminder_time": "21:00", "options": OPTIONS}
    assert "set-cookie" not in response.headers
    assert EMAIL not in response.text


def test_t8_br37_the_button_changes_or_stops_the_reminder(
    anonymous: TestClient, db: Session, token: str
) -> None:
    changed = anonymous.post(CHANGE, json={"token": token, "reminder_time": "20:30"})
    at = reminder_time(db)
    stopped = anonymous.post(CHANGE, json={"token": token, "reminder_time": None})

    assert (changed.status_code, changed.json()["reminder_time"], at) == (200, "20:30", "20:30")
    assert (stopped.json(), reminder_time(db)) == ({"reminder_time": None, "options": OPTIONS}, None)
    assert "set-cookie" not in changed.headers


def test_ac10_12_d90_opening_the_link_changes_nothing(anonymous: TestClient, db: Session, token: str) -> None:
    for _ in range(3):
        anonymous.post(READ, json={"token": token})
    get = anonymous.get(READ, params={"t": token})

    assert reminder_time(db) == "21:00"
    assert get.status_code == 405


def test_422_for_a_time_that_is_not_offered(anonymous: TestClient, token: str) -> None:
    response = anonymous.post(CHANGE, json={"token": token, "reminder_time": "22:00"})

    assert (response.status_code, response.json()["error"]["code"]) == (422, "invalid_request")


def test_br37_bad_expired_or_foreign_links_get_one_answer(
    anonymous: TestClient, db: Session, clock: FixedClock, token: str
) -> None:
    learner = user_id(db)
    *body, mac = token.split(".")
    tampered = ".".join([*body, ("A" if mac[0] != "A" else "B") + mac[1:]])
    other_user = token.replace(str(learner), str(uuid.uuid4()))
    sign_in_purpose = sign_link(REMINDER_LINK_KEY, learner, "sign_in", clock.now() + timedelta(days=30))
    other_key = sign_link(
        "another-key-of-thirty-two-characters!", learner, "reminder", clock.now() + timedelta(days=1)
    )
    bad = [
        tampered,
        other_user,
        sign_in_purpose,
        other_key,
        "v1.not-a-uuid.1.x",
        "x" * 200,
        "v2." + token[3:],
    ]

    def read(value: str) -> Response:
        db.execute(text("DELETE FROM auth_attempts"))
        db.commit()
        return anonymous.post(READ, json={"token": value})

    responses = [read(value) for value in bad]
    clock.advance(timedelta(days=30, seconds=1))
    responses.append(read(token))

    assert [(response.status_code, response.json()) for response in responses] == [(400, INVALID)] * 8
    assert anonymous.post(READ, json={"token": "x" * 201}).status_code == 422


def test_br37_a_deleted_learner_s_link_stops_working(anonymous: TestClient, db: Session, token: str) -> None:
    db.execute(text("DELETE FROM users"))
    db.commit()

    response = anonymous.post(CHANGE, json={"token": token, "reminder_time": None})

    assert (response.status_code, response.json()) == (400, INVALID)


def test_br37_a_link_stops_working_once_deletion_is_requested(
    anonymous: TestClient, db: Session, token: str
) -> None:
    db.execute(
        text("UPDATE users SET deletion_requested_at = now(), deletion_due_at = now() + interval '30 days'")
    )
    db.commit()

    read = anonymous.post(READ, json={"token": token})
    change = anonymous.post(CHANGE, json={"token": token, "reminder_time": None})

    assert [(response.status_code, response.json()) for response in (read, change)] == [(400, INVALID)] * 2
    assert reminder_time(db) == "21:00"


def test_nfr08_a_link_changes_only_its_own_learner(
    anonymous: TestClient,
    other_client: TestClient,
    db: Session,
    sender: MemorySender,
    clock: FixedClock,
    token: str,
) -> None:
    sign_in(other_client, db, sender, OTHER_EMAIL)

    anonymous.post(CHANGE, json={"token": token_for(db, clock, OTHER_EMAIL), "reminder_time": None})

    assert (reminder_time(db), reminder_time(db, OTHER_EMAIL)) == ("21:00", None)


def outbox_count(db: Session) -> int:
    found = db.scalar(text("SELECT count(*) FROM email_outbox"))
    db.rollback()
    return int(found or 0)


def test_nfr08_failed_links_have_their_own_address_limit(anonymous: TestClient, token: str) -> None:
    failures = [anonymous.post(READ, json={"token": token + "x"}) for _ in range(auth.RATE_LIMIT)]
    limited = anonymous.post(READ, json={"token": token})

    assert [response.status_code for response in failures] == [400] * auth.RATE_LIMIT
    assert (limited.status_code, limited.json()) == (400, INVALID)


def test_nfr08_failed_links_do_not_block_sign_in(
    anonymous: TestClient, client: TestClient, db: Session, token: str
) -> None:
    for _ in range(auth.RATE_LIMIT):
        anonymous.post(READ, json={"token": token + "x"})
    sent_before = outbox_count(db)

    request_link(client, OTHER_EMAIL)

    assert outbox_count(db) == sent_before + 1


def test_nfr08_sign_in_requests_do_not_block_a_valid_link(
    anonymous: TestClient, client: TestClient, db: Session, token: str
) -> None:
    for n in range(auth.RATE_LIMIT):
        request_link(client, f"dev{n}@example.com")
    sent_before = outbox_count(db)
    request_link(client, OTHER_EMAIL)
    sign_in_limited = outbox_count(db) == sent_before

    response = anonymous.post(READ, json={"token": token})

    assert sign_in_limited
    assert (response.status_code, response.json()["reminder_time"]) == (200, "21:00")


def test_nfr08_valid_links_do_not_use_the_limit(anonymous: TestClient, db: Session, token: str) -> None:
    responses = [anonymous.post(READ, json={"token": token}) for _ in range(8)]

    assert {response.status_code for response in responses} == {200}
    assert db.scalar(text("SELECT count(*) FROM auth_attempts WHERE email_hash IS NULL")) == 0


def test_spec007_without_a_key_every_link_is_refused(
    container: Container,
    settings: Settings,
    clock: FixedClock,
    sender: MemorySender,
    token: str,
) -> None:
    keyless = client_with(
        container, settings.model_copy(update={"reminder_link_key": SecretStr("")}), clock, sender
    )

    response: Response = keyless.post(READ, json={"token": token})

    assert (response.status_code, response.json()) == (400, INVALID)


def test_nfr05_the_token_is_never_logged(
    anonymous: TestClient, token: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    anonymous.post(READ, json={"token": token})
    anonymous.post(READ, json={"token": token + "x"})

    assert token not in caplog.text
