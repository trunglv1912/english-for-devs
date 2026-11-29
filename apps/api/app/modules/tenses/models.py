import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin


class UnitProgress(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "unit_progress"
    __table_args__ = (UniqueConstraint("user_id", "unit_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    unit_id: Mapped[str] = mapped_column(Text)
    concept_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    examples_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    use_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
