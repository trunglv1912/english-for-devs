import uuid

from sqlalchemy.orm import Session

from app.modules.tenses import repo
from app.modules.tenses.models import UnitProgress


def export_rows(db: Session, user_id: uuid.UUID) -> list[UnitProgress]:
    return repo.list_progress(db, user_id)
