import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, SmallInteger, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin
from app.modules.meta import service as meta

STATUSES = ("active", "finished", "expired", "discarded")
KINDS = ("full", "quick")


class StudySession(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "study_sessions"
    __table_args__ = (
        CheckConstraint(meta.sql_in("status", STATUSES), name="status"),
        CheckConstraint(meta.sql_in("minutes", meta.SESSION_MINUTES), name="minutes"),
        CheckConstraint(meta.sql_in("kind", KINDS), name="kind"),
        Index(None, "user_id", unique=True, postgresql_where=text("status = 'active'")),
        Index(None, "user_id", "study_day"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    study_day: Mapped[date] = mapped_column(Date)
    minutes: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(String(12), server_default="active")
    kind: Mapped[str] = mapped_column(String(8), server_default="full")
    steps: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class StudyReminder(Base):
    __tablename__ = "study_reminders"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    study_day: Mapped[date] = mapped_column(Date)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
