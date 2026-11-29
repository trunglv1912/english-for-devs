import uuid

from sqlalchemy.orm import Session

from app.modules.study import repo
from app.modules.study.models import StudySession


def export_rows(db: Session, user_id: uuid.UUID) -> list[StudySession]:
    return repo.list_sessions(db, user_id)
