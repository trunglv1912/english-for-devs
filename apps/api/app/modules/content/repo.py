from collections.abc import Collection

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.content.models import (
    ContentItem,
    ContentLevel,
    ContentPack,
    ContentPlacementItem,
    ContentPracticeItem,
    ContentUnit,
    ContentWord,
)

COUNTED: dict[str, type[ContentItem]] = {
    "levels": ContentLevel,
    "units": ContentUnit,
    "practice_items": ContentPracticeItem,
    "words": ContentWord,
    "placement_items": ContentPlacementItem,
}


def latest_pack(db: Session) -> ContentPack | None:
    return db.scalar(select(ContentPack).order_by(ContentPack.loaded_at.desc()).limit(1))


def count_visible(db: Session, pack: str, statuses: Collection[str]) -> dict[str, int]:
    return {
        name: db.scalars(
            select(func.count()).select_from(model).where(model.pack == pack, model.status.in_(statuses))
        ).one()
        for name, model in COUNTED.items()
    }


def visible_levels(db: Session, pack: str, statuses: Collection[str]) -> list[ContentLevel]:
    query = select(ContentLevel).where(ContentLevel.pack == pack, ContentLevel.status.in_(statuses))
    return list(db.scalars(query.order_by(ContentLevel.order)))


def visible_units(db: Session, pack: str, statuses: Collection[str]) -> list[ContentUnit]:
    query = select(ContentUnit).where(ContentUnit.pack == pack, ContentUnit.status.in_(statuses))
    return list(db.scalars(query.order_by(ContentUnit.level, ContentUnit.kind, ContentUnit.order)))


def visible_unit(db: Session, pack: str, unit_id: str, statuses: Collection[str]) -> ContentUnit | None:
    query = select(ContentUnit).where(
        ContentUnit.pack == pack, ContentUnit.id == unit_id, ContentUnit.status.in_(statuses)
    )
    return db.scalar(query)
