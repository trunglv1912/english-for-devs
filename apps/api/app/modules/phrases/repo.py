import uuid
from collections.abc import Collection
from datetime import date, datetime
from typing import Any

from sqlalchemy import ColumnElement, and_, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.phrases.models import SrsCard, SrsReview


def _reviewable(user_id: uuid.UUID, item_ids: Collection[str]) -> ColumnElement[bool]:
    return and_(
        SrsCard.user_id == user_id,
        SrsCard.reps > 0,
        SrsCard.suspended_at.is_(None),
        SrsCard.item_id.in_(item_ids),
    )


def _due(user_id: uuid.UUID, item_ids: Collection[str], before: datetime) -> ColumnElement[bool]:
    return and_(_reviewable(user_id, item_ids), SrsCard.due_at < before)


def count_due(db: Session, user_id: uuid.UUID, item_ids: Collection[str], before: datetime) -> int:
    return db.scalars(select(func.count()).where(_due(user_id, item_ids, before))).one()


def cards_due(
    db: Session, user_id: uuid.UUID, item_ids: Collection[str], before: datetime, limit: int | None
) -> list[SrsCard]:
    query = (
        select(SrsCard)
        .where(_due(user_id, item_ids, before))
        .order_by(SrsCard.due_at, SrsCard.stability.asc().nulls_first(), SrsCard.id)
        .limit(limit)
    )
    return list(db.scalars(query))


def next_due(db: Session, user_id: uuid.UUID, item_ids: Collection[str]) -> datetime | None:
    return db.scalar(select(func.min(SrsCard.due_at)).where(_reviewable(user_id, item_ids)))


def unrated_cards(db: Session, user_id: uuid.UUID, item_ids: Collection[str]) -> list[SrsCard]:
    query = select(SrsCard).where(
        SrsCard.user_id == user_id,
        SrsCard.reps == 0,
        SrsCard.suspended_at.is_(None),
        SrsCard.item_id.in_(item_ids),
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


def lock_card(db: Session, user_id: uuid.UUID, card_id: uuid.UUID) -> SrsCard | None:
    query = (
        select(SrsCard)
        .where(SrsCard.user_id == user_id, SrsCard.id == card_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.scalar(query)


def session_reviews(
    db: Session,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    card_ids: Collection[uuid.UUID],
    since: datetime,
) -> list[SrsReview]:
    outside = and_(
        SrsReview.session_id.is_(None), SrsReview.card_id.in_(card_ids), SrsReview.reviewed_at >= since
    )
    query = (
        select(SrsReview)
        .where(SrsReview.user_id == user_id, or_(SrsReview.session_id == session_id, outside))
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
