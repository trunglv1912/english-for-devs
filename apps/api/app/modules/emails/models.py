from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Index, SmallInteger, String, func, text
from sqlalchemy.dialects.postgresql import CITEXT, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin
from app.modules.meta import service as meta

STATUSES = ("pending", "sent", "failed")


class EmailOutbox(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "email_outbox"
    __table_args__ = (
        CheckConstraint(meta.sql_in("status", STATUSES), name="status"),
        Index(None, "send_after", postgresql_where=text("status = 'pending'")),
    )

    template: Mapped[str] = mapped_column(String(40))
    to_email: Mapped[str] = mapped_column(CITEXT)
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(8), server_default="pending")
    attempts: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    send_after: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
