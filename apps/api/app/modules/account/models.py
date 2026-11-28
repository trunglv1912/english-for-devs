import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin
from app.modules.meta import service as meta

D = meta.DEFAULTS


def user_fk() -> ForeignKey:
    return ForeignKey("users.id", ondelete="CASCADE")


class User(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("onboarding_step BETWEEN 1 AND 3", name="onboarding_step"),
        Index(None, "deletion_due_at", postgresql_where=text("deletion_due_at IS NOT NULL")),
    )

    email: Mapped[str] = mapped_column(CITEXT, unique=True)
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consent_version: Mapped[str] = mapped_column(String(20))
    onboarding_step: Mapped[int] = mapped_column(SmallInteger, server_default="1")
    onboarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deletion_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deletion_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deletion_reminded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UserSettings(CreatedAtMixin, Base):
    __tablename__ = "user_settings"
    __table_args__ = (
        CheckConstraint(meta.sql_in("explanation_lang", meta.LANGUAGE_IDS), name="explanation_lang"),
        CheckConstraint(meta.sql_in("industry", meta.INDUSTRIES), name="industry"),
        CheckConstraint(meta.sql_in("role", meta.ROLES), name="role"),
        CheckConstraint(meta.sql_in("goal", meta.GOALS), name="goal"),
        CheckConstraint(meta.sql_in("session_minutes", meta.SESSION_MINUTES), name="session_minutes"),
        CheckConstraint(meta.sql_in("reminder_time", meta.REMINDER_TIMES), name="reminder_time"),
        CheckConstraint(
            meta.sql_in("new_phrases_per_day", meta.NEW_PHRASES_PER_DAY), name="new_phrases_per_day"
        ),
        CheckConstraint(meta.sql_in("appearance", meta.APPEARANCES), name="appearance"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(user_fk(), primary_key=True)
    explanation_lang: Mapped[str] = mapped_column(String(8), server_default=D.explanation_lang)
    industry: Mapped[str] = mapped_column(String(32), server_default=D.industry)
    role: Mapped[str] = mapped_column(String(32), server_default=D.role)
    role_other: Mapped[str | None] = mapped_column(String(80))
    goal: Mapped[str] = mapped_column(String(32), server_default=D.goal)
    session_minutes: Mapped[int] = mapped_column(SmallInteger, server_default=str(D.session_minutes))
    reminder_time: Mapped[str | None] = mapped_column(String(5), server_default=D.reminder_time)
    new_phrases_per_day: Mapped[int] = mapped_column(SmallInteger, server_default=str(D.new_phrases_per_day))
    appearance: Mapped[str] = mapped_column(String(8), server_default=D.appearance)
    keep_original: Mapped[bool] = mapped_column(Boolean, server_default="false")
    timezone: Mapped[str] = mapped_column(String(64), server_default=D.timezone)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Teacher(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "teachers"
    __table_args__ = (UniqueConstraint("user_id", "email"),)

    user_id: Mapped[uuid.UUID] = mapped_column(user_fk())
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(CITEXT)
