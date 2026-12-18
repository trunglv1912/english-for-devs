import logging
from collections.abc import Callable, Collection
from datetime import datetime, timedelta
from functools import partial
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from app.core.deps import ClockDep, JobsDep, SenderDep, SessionFactoryDep, SettingsDep
from app.core.ports import Clock, EmailSender
from app.modules.emails import repo
from app.modules.emails.models import EmailOutbox
from app.modules.emails.templates import TOKEN_TEMPLATES, TemplateName, render

log = logging.getLogger("app.emails")

PAYLOAD_LIFETIME = timedelta(minutes=15)
REMINDER_LIFETIME = timedelta(minutes=90)
RETENTION = timedelta(days=7)
BATCH_SIZE = 20
MAX_ATTEMPTS = 5


def queue(db: Session, template: TemplateName, to_email: str, payload: dict[str, str], now: datetime) -> None:
    repo.add(db, template, to_email, payload, now)


def sent_at(db: Session, template: TemplateName, to_email: str, since: datetime) -> datetime | None:
    return repo.last_sent_at(db, template, to_email, since)


def requeue(
    db: Session, template: TemplateName, to_email: str, payload: dict[str, str], now: datetime
) -> None:
    repo.delete_unsent(db, template, to_email)
    repo.add(db, template, to_email, payload, now)


def _fail_stale(db: Session, now: datetime) -> int:
    tokens = repo.fail_stale(db, TOKEN_TEMPLATES, now - PAYLOAD_LIFETIME)
    return tokens + repo.fail_stale(db, ("email.reminder",), now - REMINDER_LIFETIME)


def _send_one(row: EmailOutbox, sender: EmailSender, product: str, now: datetime) -> bool:
    try:
        sender.send(render(row.template, row.to_email, row.payload or {}, product))
    except Exception:
        row.attempts += 1
        row.send_after = now + timedelta(minutes=row.attempts)
        row.status = "failed" if row.attempts >= MAX_ATTEMPTS else "pending"
        row.payload = None if row.status == "failed" else row.payload
        log.warning("email send failed id=%s attempts=%s", row.id, row.attempts)
        return False
    row.status = "sent"
    row.sent_at = now
    row.payload = None
    return True


def _drain_batch(
    factory: sessionmaker[Session], sender: EmailSender, now: datetime, product: str
) -> tuple[int, int, int]:
    with factory() as db:
        failed = _fail_stale(db, now)
        rows = repo.claim_due(db, now, BATCH_SIZE)
        sent = sum(_send_one(row, sender, product, now) for row in rows)
        failed += sum(row.status == "failed" for row in rows)
        db.commit()
    return len(rows), sent, failed


def drain(factory: sessionmaker[Session], sender: EmailSender, clock: Clock, product: str) -> int:
    total = failed = 0
    claimed = BATCH_SIZE
    while claimed == BATCH_SIZE:
        claimed, sent, dropped = _drain_batch(factory, sender, clock.now(), product)
        total += sent
        failed += dropped
    log.info("outbox drained sent=%s failed=%s", total, failed, extra={"sent": total, "failed": failed})
    return total


def drain_later(
    jobs: JobsDep, factory: SessionFactoryDep, sender: SenderDep, clock: ClockDep, settings: SettingsDep
) -> Callable[[], None]:
    def kick() -> None:
        jobs.enqueue("drain-outbox", partial(drain, factory, sender, clock, settings.product_name))

    return kick


DrainLater = Annotated[Callable[[], None], Depends(drain_later)]


def cleanup(db: Session, now: datetime) -> dict[str, int]:
    return {
        "outbox_scrubbed": _fail_stale(db, now),
        "outbox_deleted": repo.delete_finished_before(db, now - RETENTION),
    }


def forget(db: Session, emails: Collection[str]) -> int:
    return repo.delete_to(db, emails)
