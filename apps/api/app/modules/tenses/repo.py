import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.tenses.models import UnitProgress


def list_progress(db: Session, user_id: uuid.UUID) -> list[UnitProgress]:
    query = select(UnitProgress).where(UnitProgress.user_id == user_id)
    return list(db.scalars(query.order_by(UnitProgress.created_at, UnitProgress.id)))


def mark_step(db: Session, user_id: uuid.UUID, unit_id: str, column: str, now: datetime) -> None:
    query = insert(UnitProgress).values(
        {"user_id": user_id, "unit_id": unit_id, column: now, "updated_at": now, "created_at": now}
    )
    stored = getattr(UnitProgress, column)
    db.execute(
        query.on_conflict_do_update(
            index_elements=["user_id", "unit_id"],
            set_={column: func.coalesce(stored, query.excluded[column]), "updated_at": now},
        )
    )
