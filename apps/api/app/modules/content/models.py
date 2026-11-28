from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, declared_attr, mapped_column

from app.core.db import Base
from app.modules.meta import service as meta

STATUSES = ("draft", "in_review", "approved", "needs_changes", "retired")
STATUS_CHECK = meta.sql_in("status", STATUSES)


class ContentPack(Base):
    __tablename__ = "content_packs"

    pack: Mapped[str] = mapped_column(String(40), primary_key=True)
    version: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(16))
    loaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    manifest: Mapped[dict[str, Any]] = mapped_column(JSONB)


class ContentItem:
    id: Mapped[str] = mapped_column(Text, primary_key=True)
    order: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16))
    version: Mapped[int] = mapped_column(Integer)
    body: Mapped[dict[str, Any]] = mapped_column(JSONB)

    @declared_attr
    def pack(cls) -> Mapped[str]:
        return mapped_column(ForeignKey("content_packs.pack", ondelete="CASCADE"))

    @declared_attr.directive
    def __table_args__(cls) -> tuple[object, ...]:
        return (CheckConstraint(STATUS_CHECK, name="status"),)


class LevelItem(ContentItem):
    @declared_attr
    def level(cls) -> Mapped[str]:
        return mapped_column(ForeignKey("content_levels.id", ondelete="CASCADE"))

    @declared_attr.directive
    def __table_args__(cls) -> tuple[object, ...]:
        return (CheckConstraint(STATUS_CHECK, name="status"), Index(None, "pack", "level"))


class ContentLevel(ContentItem, Base):
    __tablename__ = "content_levels"


class ContentUnit(LevelItem, Base):
    __tablename__ = "content_units"

    kind: Mapped[str] = mapped_column(String(16))


class ContentPracticeItem(LevelItem, Base):
    __tablename__ = "content_practice_items"
    __table_args__ = (
        CheckConstraint(STATUS_CHECK, name="status"),
        Index(None, "pack", "level"),
        Index(None, "unit_id"),
    )

    unit_id: Mapped[str] = mapped_column(ForeignKey("content_units.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(16))


class ContentWord(LevelItem, Base):
    __tablename__ = "content_words"

    topic: Mapped[str] = mapped_column(String(80))


class ContentPlacementItem(LevelItem, Base):
    __tablename__ = "content_placement_items"

    type: Mapped[str] = mapped_column(String(16))
