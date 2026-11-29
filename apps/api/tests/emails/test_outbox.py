import smtplib
import ssl
from datetime import timedelta
from email.message import EmailMessage
from typing import Any, ClassVar, Self

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.adapters.smtp.sender import SmtpSender
from app.core.container import Container
from app.core.ports import Email
from app.modules.emails import service as emails
from app.modules.emails.templates import render
from tests.support import EMAIL, PRODUCT, BrokenSender, allowlist, request_link


def outbox(db: Session) -> list[Any]:
    db.expire_all()
    return list(db.execute(text("SELECT status, payload, attempts FROM email_outbox")))


def test_adr015_d4_payload_is_scrubbed_once_sent(
    client: TestClient, db: Session, sender: MemorySender
) -> None:
    allowlist(db)
    request_link(client)

    assert [(row.status, row.payload) for row in outbox(db)] == [("sent", None)]
    assert len(sender.sent) == 1


def test_adr015_d4_failed_send_retries_then_is_scrubbed_after_15_minutes(
    container: Container, db: Session, clock: FixedClock
) -> None:
    emails.queue(
        db, "email.signIn", EMAIL, {"link": "http://127.0.0.1:3000/auth/confirm/?t=abc"}, clock.now()
    )
    db.commit()
    factory = container.session_factory

    assert emails.drain(factory, BrokenSender(), clock, PRODUCT) == 0
    assert [(row.status, row.attempts) for row in outbox(db)] == [("pending", 1)]

    clock.advance(timedelta(minutes=15, seconds=1))
    memory = MemorySender()
    assert emails.drain(factory, memory, clock, PRODUCT) == 0
    assert [(row.status, row.payload) for row in outbox(db)] == [("failed", None)]
    assert memory.sent == []


def test_drain_sends_every_due_row_not_one_batch(
    container: Container, db: Session, clock: FixedClock
) -> None:
    rows = 2 * emails.BATCH_SIZE + 5
    for n in range(rows):
        emails.queue(db, "email.waitlist", f"dev{n}@example.com", {}, clock.now())
    db.commit()
    memory = MemorySender()

    assert emails.drain(container.session_factory, memory, clock, PRODUCT) == rows
    assert len(memory.sent) == rows


def test_one_bad_payload_fails_only_its_row(container: Container, db: Session, clock: FixedClock) -> None:
    emails.queue(db, "email.signIn", EMAIL, {}, clock.now())
    emails.queue(db, "email.waitlist", EMAIL, {}, clock.now() + timedelta(seconds=1))
    db.commit()
    clock.advance(timedelta(seconds=1))
    memory = MemorySender()

    assert emails.drain(container.session_factory, memory, clock, PRODUCT) == 1
    assert sorted((row.status, row.attempts) for row in outbox(db)) == [("pending", 1), ("sent", 0)]


def test_adr015_d4_cleanup_scrubs_stale_token_payloads_only(db: Session, clock: FixedClock) -> None:
    emails.queue(db, "email.signIn", EMAIL, {"link": "http://x.example.com/?t=a"}, clock.now())
    emails.queue(db, "email.waitlist", EMAIL, {}, clock.now())
    db.commit()

    assert emails.cleanup(db, clock.now() + timedelta(minutes=16))["outbox_scrubbed"] == 1


REMINDER = {
    "time": "21:00",
    "lines": "10 phrases to review",
    "link": "http://x.example.com/today/",
    "change_link": "http://x.example.com/reminder/?t=a",
    "stop_link": "http://x.example.com/reminder/?t=a&stop=1",
}


@pytest.mark.parametrize(
    ("late", "sent"), [(timedelta(minutes=89), 1), (timedelta(minutes=90, seconds=1), 0)]
)
def test_br35_a_reminder_is_sent_only_inside_its_90_minute_window(
    container: Container, db: Session, clock: FixedClock, late: timedelta, sent: int
) -> None:
    emails.queue(db, "email.reminder", EMAIL, REMINDER, clock.now())
    db.commit()
    clock.advance(late)
    memory = MemorySender()

    assert emails.drain(container.session_factory, memory, clock, PRODUCT) == sent
    assert len(memory.sent) == sent
    assert [row.payload for row in outbox(db)] == [None]


def test_br37_cleanup_scrubs_a_stale_reminder_and_its_link(db: Session, clock: FixedClock) -> None:
    emails.queue(db, "email.reminder", EMAIL, REMINDER, clock.now())
    db.commit()

    assert emails.cleanup(db, clock.now() + timedelta(minutes=89))["outbox_scrubbed"] == 0
    assert emails.cleanup(db, clock.now() + timedelta(minutes=91))["outbox_scrubbed"] == 1
    db.commit()
    assert [(row.status, row.payload) for row in outbox(db)] == [("failed", None)]


def test_ac10_13_mail_without_a_token_is_still_sent_after_15_minutes(
    container: Container, db: Session, clock: FixedClock
) -> None:
    payload = {"due_date": "Dec 1", "days_left": "7", "link": "http://x.example.com/settings/"}
    emails.queue(db, "email.deletionReminder", EMAIL, payload, clock.now())
    db.commit()
    assert emails.drain(container.session_factory, BrokenSender(), clock, PRODUCT) == 0

    clock.advance(timedelta(minutes=20))
    memory = MemorySender()

    assert emails.drain(container.session_factory, memory, clock, PRODUCT) == 1
    assert [mail.to for mail in memory.sent] == [EMAIL]


@pytest.mark.parametrize(
    ("template", "payload", "subject"),
    [
        ("email.signIn", {"link": "http://x.example.com/?t=a"}, "Your sign-in link"),
        ("email.waitlist", {}, f"{PRODUCT} is not open yet"),
        ("email.deleteConfirm", {"link": "http://x.example.com/?t=a"}, "Confirm account deletion"),
        (
            "email.deletionReminder",
            {"due_date": "Dec 1", "days_left": "7", "link": "http://x"},
            "Your account will be deleted Dec 1",
        ),
    ],
)
def test_email_templates_have_short_subjects_text_and_escaped_html(
    template: str, payload: dict[str, str], subject: str
) -> None:
    rendered = render(template, EMAIL, payload, PRODUCT)

    assert rendered.subject == subject
    assert len(rendered.subject) < 45
    assert rendered.text.startswith(f"{PRODUCT}\n")
    assert rendered.html.startswith("<!doctype html>")
    assert "Didn't" not in rendered.html or "Didn&#x27;t" in rendered.html
    for value in payload.values():
        assert value in rendered.text


def test_unknown_template_is_refused() -> None:
    with pytest.raises(ValueError, match="unknown email template"):
        render("email.nope", EMAIL, {}, PRODUCT)


class CapturingSmtp:
    messages: ClassVar[list[EmailMessage]] = []
    calls: ClassVar[list[tuple[object, ...]]] = []

    def __init__(self, host: str, port: int, timeout: int) -> None:
        self.address = (host, port, timeout)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def starttls(self, context: ssl.SSLContext) -> None:
        self.calls.append(("starttls", context.verify_mode, context.check_hostname))

    def login(self, user: str, password: str) -> None:
        self.calls.append(("login", user, password))

    def send_message(self, message: EmailMessage) -> None:
        self.calls.append(("send",))
        self.messages.append(message)


@pytest.fixture
def smtp(monkeypatch: pytest.MonkeyPatch) -> type[CapturingSmtp]:
    monkeypatch.setattr(smtplib, "SMTP", CapturingSmtp)
    CapturingSmtp.calls.clear()
    return CapturingSmtp


def smtp_sender(**overrides: Any) -> SmtpSender:
    options: dict[str, Any] = {"starttls": False, "username": "", "password": None, **overrides}
    return SmtpSender("127.0.0.1", 1025, "hello@example.com", PRODUCT, **options)


def sign_in_email() -> Email:
    return render("email.signIn", EMAIL, {"link": "http://x.example.com/?t=a"}, PRODUCT)


def test_smtp_sender_sends_multipart_text_and_html_from_product_name(smtp: type[CapturingSmtp]) -> None:
    smtp_sender().send(sign_in_email())

    assert smtp.calls == [("send",)]
    message = smtp.messages[-1]
    assert message["From"] == f"{PRODUCT} <hello@example.com>"
    assert message.get_content_type() == "multipart/alternative"
    assert [part.get_content_type() for part in message.iter_parts()] == ["text/plain", "text/html"]


def test_nfr08_smtp_sender_upgrades_to_verified_tls_before_login(smtp: type[CapturingSmtp]) -> None:
    sender = smtp_sender(starttls=True, username="mailer", password=SecretStr("smtp-pass-for-tests"))

    sender.send(sign_in_email())

    assert smtp.calls == [
        ("starttls", ssl.CERT_REQUIRED, True),
        ("login", "mailer", "smtp-pass-for-tests"),
        ("send",),
    ]
    assert "smtp-pass-for-tests" not in repr(vars(sender))
