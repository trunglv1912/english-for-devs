import uuid

from sqlalchemy.orm import Session

from app.modules.practice import repo
from app.modules.practice.models import PracticeAttempt, PracticeRun


def export_runs(db: Session, user_id: uuid.UUID) -> list[PracticeRun]:
    return repo.list_runs(db, user_id)


def export_attempts(db: Session, user_id: uuid.UUID) -> list[PracticeAttempt]:
    return repo.list_attempts(db, user_id)
