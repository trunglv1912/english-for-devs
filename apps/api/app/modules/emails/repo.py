from collections.abc import Collection
from datetime import datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.db import affected
from app.modules.emails.models import EmailOutbox


def add(db: Session, template: str, to_email: str, payload: dict[str, Any], now: datetime) -> None:
    db.add(EmailOutbox(template=template, to_email=to_email, payload=payload, created_at=now, send_after=now))
    db.flush()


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


def delete_sent_before(db: Session, sent_before: datetime) -> int:
    query = delete(EmailOutbox).where(EmailOutbox.status == "sent", EmailOutbox.sent_at < sent_before)
    return affected(db, query)
