import uuid
from collections.abc import Collection
from datetime import date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.phrases.models import SrsCard, SrsReview


def count_due(db: Session, user_id: uuid.UUID, item_ids: Collection[str], before: datetime) -> int:
    query = select(func.count()).where(
        SrsCard.user_id == user_id, SrsCard.reps > 0, SrsCard.item_id.in_(item_ids), SrsCard.due_at < before
    )
    return db.scalars(query).one()


def cards_due(
    db: Session, user_id: uuid.UUID, item_ids: Collection[str], before: datetime, limit: int
) -> list[SrsCard]:
    query = (
        select(SrsCard)
        .where(
            SrsCard.user_id == user_id,
            SrsCard.reps > 0,
            SrsCard.item_id.in_(item_ids),
            SrsCard.due_at < before,
        )
        .order_by(SrsCard.due_at, SrsCard.stability.asc().nulls_first(), SrsCard.id)
        .limit(limit)
    )
    return list(db.scalars(query))


def unrated_cards(db: Session, user_id: uuid.UUID, item_ids: Collection[str]) -> list[SrsCard]:
    query = select(SrsCard).where(
        SrsCard.user_id == user_id, SrsCard.reps == 0, SrsCard.item_id.in_(item_ids)
    )
    return list(db.scalars(query))


def count_introduced_since(db: Session, user_id: uuid.UUID, day: date) -> int:
    query = select(func.count()).where(SrsCard.user_id == user_id, SrsCard.introduced_on >= day)
    return db.scalars(query).one()


def item_ids(db: Session, user_id: uuid.UUID) -> list[str]:
    return list(db.scalars(select(SrsCard.item_id).where(SrsCard.user_id == user_id)))


def insert_cards(
    db: Session, user_id: uuid.UUID, kind: str, items: list[str], day: date, now: datetime
) -> list[uuid.UUID]:
    if not items:
        return []
    rows = [
        {"user_id": user_id, "item_kind": kind, "item_id": item, "introduced_on": day, "due_at": now}
        for item in items
    ]
    db.execute(insert(SrsCard).values(rows).on_conflict_do_nothing())
    query = select(SrsCard.item_id, SrsCard.id).where(
        SrsCard.user_id == user_id, SrsCard.item_kind == kind, SrsCard.item_id.in_(items)
    )
    ids = {item: card_id for item, card_id in db.execute(query)}
    return [ids[item] for item in items]


def get_cards(db: Session, user_id: uuid.UUID, card_ids: Collection[uuid.UUID]) -> list[SrsCard]:
    return list(db.scalars(select(SrsCard).where(SrsCard.user_id == user_id, SrsCard.id.in_(card_ids))))


def get_card(db: Session, user_id: uuid.UUID, card_id: uuid.UUID) -> SrsCard | None:
    return db.scalar(select(SrsCard).where(SrsCard.user_id == user_id, SrsCard.id == card_id))


def lock_card(db: Session, user_id: uuid.UUID, card_id: uuid.UUID) -> SrsCard:
    query = (
        select(SrsCard)
        .where(SrsCard.user_id == user_id, SrsCard.id == card_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.scalars(query).one()


def session_reviews(db: Session, user_id: uuid.UUID, session_id: uuid.UUID) -> list[SrsReview]:
    query = (
        select(SrsReview)
        .where(SrsReview.user_id == user_id, SrsReview.session_id == session_id)
        .order_by(SrsReview.reviewed_at, SrsReview.created_at)
    )
    return list(db.scalars(query))


def find_review(db: Session, user_id: uuid.UUID, review_id: uuid.UUID) -> SrsReview | None:
    return db.scalar(select(SrsReview).where(SrsReview.user_id == user_id, SrsReview.id == review_id))


def insert_review(db: Session, values: dict[str, Any]) -> bool:
    query = insert(SrsReview).values(values).on_conflict_do_nothing().returning(SrsReview.id)
    return db.scalar(query) is not None


def list_cards(db: Session, user_id: uuid.UUID) -> list[SrsCard]:
    query = select(SrsCard).where(SrsCard.user_id == user_id).order_by(SrsCard.created_at, SrsCard.id)
    return list(db.scalars(query))


def list_reviews(db: Session, user_id: uuid.UUID) -> list[SrsReview]:
    query = (
        select(SrsReview).where(SrsReview.user_id == user_id).order_by(SrsReview.reviewed_at, SrsReview.id)
    )
    return list(db.scalars(query))
