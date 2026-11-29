import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin
from app.modules.meta import service as meta

RUN_KINDS = ("unit",)
RUN_STATUSES = ("active", "passed", "failed")
OUTCOMES = ("right", "also", "wrong", "check")
GRADERS = ("rule", "self")


class PracticeRun(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "practice_runs"
    __table_args__ = (
        CheckConstraint(meta.sql_in("kind", RUN_KINDS), name="kind"),
        CheckConstraint(meta.sql_in("status", RUN_STATUSES), name="status"),
        CheckConstraint("right_count >= 0", name="right_count"),
        CheckConstraint("(status = 'active') = (finished_at IS NULL)", name="finished_at"),
        Index(None, "user_id", "kind", "ref", unique=True, postgresql_where=text("status = 'active'")),
        Index(None, "user_id", "kind", "ref", "status"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(8))
    ref: Mapped[str] = mapped_column(Text)
    item_ids: Mapped[list[str]] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(8), server_default="active")
    right_count: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PracticeAttempt(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "practice_attempts"
    __table_args__ = (
        CheckConstraint(meta.sql_in("outcome", OUTCOMES), name="outcome"),
        CheckConstraint(meta.sql_in("graded_by", GRADERS), name="graded_by"),
        UniqueConstraint("run_id", "item_id"),
        Index(None, "user_id", "answered_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("practice_runs.id", ondelete="CASCADE"))
    item_id: Mapped[str] = mapped_column(Text)
    item_version: Mapped[int] = mapped_column(Integer)
    answer: Mapped[str] = mapped_column(String(300))
    outcome: Mapped[str] = mapped_column(String(8))
    graded_by: Mapped[str] = mapped_column(String(4))
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
