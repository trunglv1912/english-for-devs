import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Double,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin
from app.modules.meta import service as meta

ITEM_KINDS = ("word",)


class SrsCard(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "srs_cards"
    __table_args__ = (
        CheckConstraint(meta.sql_in("item_kind", ITEM_KINDS), name="item_kind"),
        CheckConstraint("state BETWEEN 1 AND 3", name="state"),
        UniqueConstraint("user_id", "item_kind", "item_id"),
        Index(None, "user_id", "due_at"),
        Index(None, "user_id", "introduced_on"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    item_kind: Mapped[str] = mapped_column(String(16))
    item_id: Mapped[str] = mapped_column(Text)
    introduced_on: Mapped[date] = mapped_column(Date)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state: Mapped[int] = mapped_column(SmallInteger, server_default="1")
    step: Mapped[int | None] = mapped_column(SmallInteger)
    stability: Mapped[float | None] = mapped_column(Double)
    difficulty: Mapped[float | None] = mapped_column(Double)
    last_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reps: Mapped[int] = mapped_column(Integer, server_default="0")
    lapses: Mapped[int] = mapped_column(Integer, server_default="0")
    suspended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SrsReview(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "srs_reviews"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 4", name="rating"),
        Index(None, "card_id"),
        Index(None, "session_id"),
        Index(None, "user_id", "reviewed_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    card_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("srs_cards.id", ondelete="CASCADE"))
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("study_sessions.id", ondelete="SET NULL"))
    rating: Mapped[int] = mapped_column(SmallInteger)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    state_before: Mapped[int] = mapped_column(SmallInteger)
    due_before: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    due_after: Mapped[datetime] = mapped_column(DateTime(timezone=True))
