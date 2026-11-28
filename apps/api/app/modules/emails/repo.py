from collections.abc import Collection
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.db import affected
from app.modules.emails.models import EmailOutbox


def add(db: Session, template: str, to_email: str, payload: dict[str, Any], now: datetime) -> None:
    db.add(EmailOutbox(template=template, to_email=to_email, payload=payload, created_at=now, send_after=now))
    db.flush()


def last_sent_at(db: Session, template: str, to_email: str, since: datetime) -> datetime | None:
    query = select(func.max(EmailOutbox.sent_at)).where(
        EmailOutbox.template == template,
        EmailOutbox.to_email == to_email,
        EmailOutbox.status == "sent",
        EmailOutbox.created_at >= since,
    )
    return db.scalar(query)


def delete_unsent(db: Session, template: str, to_email: str) -> None:
    db.execute(
        delete(EmailOutbox).where(
            EmailOutbox.template == template, EmailOutbox.to_email == to_email, EmailOutbox.status != "sent"
        )
    )


def claim_due(db: Session, now: datetime, limit: int) -> list[EmailOutbox]:
    query = (
        select(EmailOutbox)
        .where(EmailOutbox.status == "pending", EmailOutbox.send_after <= now)
        .order_by(EmailOutbox.send_after)
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    return list(db.scalars(query))


def fail_stale(db: Session, templates: Collection[str], created_before: datetime) -> int:
    query = (
        update(EmailOutbox)
        .where(
            EmailOutbox.status == "pending",
            EmailOutbox.template.in_(templates),
            EmailOutbox.created_at < created_before,
        )
        .values(status="failed", payload=None)
    )
    return affected(db, query)


def delete_finished_before(db: Session, created_before: datetime) -> int:
    query = delete(EmailOutbox).where(
        EmailOutbox.status.in_(("sent", "failed")), EmailOutbox.created_at < created_before
    )
    return affected(db, query)


def delete_to(db: Session, emails: Collection[str]) -> int:
    return affected(db, delete(EmailOutbox).where(EmailOutbox.to_email.in_(emails)))
