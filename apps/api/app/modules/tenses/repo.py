import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.tenses.models import UnitProgress


def list_progress(db: Session, user_id: uuid.UUID) -> list[UnitProgress]:
    query = select(UnitProgress).where(UnitProgress.user_id == user_id)
    return list(db.scalars(query.order_by(UnitProgress.created_at, UnitProgress.id)))
