import uuid

from sqlalchemy.orm import Session

from app.modules.phrases import repo
from app.modules.phrases.models import SrsCard, SrsReview


def export_cards(db: Session, user_id: uuid.UUID) -> list[SrsCard]:
    return repo.list_cards(db, user_id)


def export_reviews(db: Session, user_id: uuid.UUID) -> list[SrsReview]:
    return repo.list_reviews(db, user_id)
