import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.practice.models import PracticeAttempt, PracticeRun


def list_runs(db: Session, user_id: uuid.UUID) -> list[PracticeRun]:
    query = select(PracticeRun).where(PracticeRun.user_id == user_id)
    return list(db.scalars(query.order_by(PracticeRun.started_at, PracticeRun.id)))


def list_attempts(db: Session, user_id: uuid.UUID) -> list[PracticeAttempt]:
    query = select(PracticeAttempt).where(PracticeAttempt.user_id == user_id)
    return list(db.scalars(query.order_by(PracticeAttempt.answered_at, PracticeAttempt.id)))
