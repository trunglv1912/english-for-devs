import threading
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.modules.auth import service
from tests.conftest import client_with
from tests.support import (
    EMAIL,
    ORIGIN,
    OTHER_EMAIL,
    allowlist,
    finish_onboarding,
    request_link,
    sign_in,
)

PROXY_SECRET = "edge-secret-for-tests"
OK_BODY = '{"ok":true}'


def outbox_templates(db: Session) -> list[str]:
    return list(db.scalars(text("SELECT template FROM email_outbox ORDER BY created_at, id")))


def link(client: TestClient, email: str, ip: str = "203.0.113.7") -> tuple[int, str]:
    headers = {"X-Client-IP": ip, "X-Origin-Auth": PROXY_SECRET}
    response = client.post("/api/auth/link", json={"email": email}, headers=headers)
    return response.status_code, response.text


@pytest.fixture
def proxied(container: Container, clock: FixedClock, sender: MemorySender) -> TestClient:
    settings = container.settings.model_copy(update={"trust_proxy_secret": SecretStr(PROXY_SECRET)})
    return client_with(container, settings, clock, sender)


def test_ac10_9_a7_same_response_for_known_unknown_not_invited_and_limited(
    client: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    sign_in(other_client, db, sender, OTHER_EMAIL)
    allowlist(db, EMAIL)
    sender.sent.clear()

    responses = {
        "known": client.post("/api/auth/link", json={"email": OTHER_EMAIL}),
        "invited": client.post("/api/auth/link", json={"email": EMAIL}),
        "not_invited": client.post("/api/auth/link", json={"email": "sarah@example.com"}),
    }
    for _ in range(5):
        client.post("/api/auth/link", json={"email": "lan.pham@example.com"})
    sender.sent.clear()
    responses["limited"] = client.post("/api/auth/link", json={"email": "lan.pham@example.com"})

    assert {(r.status_code, r.text) for r in responses.values()} == {(202, OK_BODY)}
    assert sender.sent == []


@pytest.mark.parametrize(
    ("invited", "known", "template"),
    [(True, False, "email.signIn"), (False, True, "email.signIn"), (False, False, "email.waitlist")],
)
def test_ac10_9_a7_right_template_is_queued(
    client: TestClient,
    other_client: TestClient,
    db: Session,
    sender: MemorySender,
    invited: bool,
    known: bool,
    template: str,
) -> None:
    if known:
        sign_in(other_client, db, sender, EMAIL)
        db.execute(text("DELETE FROM allowlist"))
        db.commit()
    if invited:
        allowlist(db, EMAIL)
    db.execute(text("DELETE FROM email_outbox"))
    db.commit()
    sender.sent.clear()

    client.post("/api/auth/link", json={"email": EMAIL})

    assert outbox_templates(db) == [template]
    assert [mail.to for mail in sender.sent] == [EMAIL]


def test_a7_waitlist_email_has_no_link_and_no_promise(client: TestClient, sender: MemorySender) -> None:
    client.post("/api/auth/link", json={"email": EMAIL})

    mail = sender.sent[0]
    assert "?t=" not in mail.text
    assert "by invitation for now" in mail.text
    assert "write" not in f"{mail.text} {mail.html}"


def test_a4_limit_per_email_same_response_and_no_mail(
    proxied: TestClient, db: Session, sender: MemorySender
) -> None:
    allowlist(db)

    results = [link(proxied, EMAIL, ip=f"203.0.113.{n}") for n in range(7)]

    assert set(results) == {(202, OK_BODY)}
    assert len(sender.sent) == 5


def test_a4_limit_per_ip_same_response_and_no_mail(
    proxied: TestClient, db: Session, sender: MemorySender
) -> None:
    emails = [f"dev{n}@example.com" for n in range(7)]
    for email in emails:
        allowlist(db, email)

    results = [link(proxied, email) for email in emails]

    assert set(results) == {(202, OK_BODY)}
    assert len(sender.sent) == 5


def test_a4_untrusted_client_ip_header_does_not_reset_the_ip_limit(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    emails = [f"dev{n}@example.com" for n in range(7)]
    for email in emails:
        allowlist(db, email)

    for n, email in enumerate(emails):
        client.post("/api/auth/link", json={"email": email}, headers={"X-Client-IP": f"198.51.100.{n}"})

    assert len(sender.sent) == 5


def test_a4_limit_lifts_after_one_hour(
    proxied: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    allowlist(db)
    for _ in range(6):
        link(proxied, EMAIL)
    clock.advance(timedelta(minutes=61))

    link(proxied, EMAIL)

    assert len(sender.sent) == 6


def test_a4_limited_requests_do_not_extend_the_lock_out(
    client: TestClient, db: Session, sender: MemorySender, clock: FixedClock
) -> None:
    allowlist(db)
    for _ in range(5):
        request_link(client)
    clock.advance(timedelta(minutes=30))
    for _ in range(5):
        request_link(client)
    clock.advance(timedelta(minutes=31))

    request_link(client)

    assert len(sender.sent) == 6
    assert db.scalar(text("SELECT count(*) FROM auth_attempts")) == 6


def test_a4_parallel_requests_never_exceed_the_limit(
    container: Container, db: Session, clock: FixedClock
) -> None:
    allowlist(db)
    barrier = threading.Barrier(10)

    def attempt() -> None:
        with container.session_factory() as session:
            barrier.wait()
            service.request_link(session, "key", ORIGIN, EMAIL, "203.0.113.7", clock.now())

    threads = [threading.Thread(target=attempt) for _ in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert db.scalar(text("SELECT count(*) FROM auth_attempts")) == 5
    assert db.scalar(text("SELECT count(*) FROM email_outbox")) == 5


def test_a4_rate_limit_table_holds_no_address(client: TestClient, db: Session) -> None:
    client.post("/api/auth/link", json={"email": EMAIL})

    row = db.execute(text("SELECT email_hash, ip_hash FROM auth_attempts")).one()
    assert EMAIL.encode() not in row.email_hash
    assert len(row.email_hash) == len(row.ip_hash) == 32


def test_link_normalises_email(client: TestClient, db: Session, sender: MemorySender) -> None:
    allowlist(db)

    client.post("/api/auth/link", json={"email": "  Minh.Tran@Example.COM "})

    assert [(mail.to, mail.subject) for mail in sender.sent] == [(EMAIL, "Your sign-in link")]


def test_nfr05_over_long_email_is_422_naming_only_the_field(client: TestClient) -> None:
    long_email = f"{'a' * 64}@{'b' * 63}.{'c' * 63}.{'d' * 63}.example.com"

    response = client.post("/api/auth/link", json={"email": long_email})

    assert response.status_code == 422
    assert response.json() == {"error": {"code": "invalid_request", "message": "invalid fields: body.email"}}


def test_link_rejects_malformed_email_with_error_shape(client: TestClient) -> None:
    response = client.post("/api/auth/link", json={"email": "not-an-email"})

    assert response.status_code == 422
    assert response.json() == {"error": {"code": "invalid_request", "message": "invalid fields: body.email"}}


def test_ac10_8_returning_user_link_leads_to_today(
    client: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    sign_in(client, db, sender)
    finish_onboarding(client)

    assert sign_in(other_client, db, sender) == "today"
