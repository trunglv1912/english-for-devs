from collections.abc import Collection

from sqlalchemy import Select, func, select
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


def _words_in_order(pack: str, statuses: Collection[str]) -> Select[ContentWord]:
    return (
        select(ContentWord)
        .join(ContentLevel, ContentLevel.id == ContentWord.level)
        .where(ContentWord.pack == pack, ContentWord.status.in_(statuses))
        .order_by(ContentLevel.order, ContentWord.order, ContentWord.id)
    )


def visible_words(
    db: Session, pack: str, statuses: Collection[str], ids: Collection[str]
) -> list[ContentWord]:
    return list(db.scalars(_words_in_order(pack, statuses).where(ContentWord.id.in_(ids))))


def words_in_order(db: Session, pack: str, statuses: Collection[str], limit: int) -> list[ContentWord]:
    return list(db.scalars(_words_in_order(pack, statuses).limit(limit)))


def visible_word_ids(db: Session, pack: str, statuses: Collection[str]) -> list[str]:
    query = select(ContentWord.id).where(ContentWord.pack == pack, ContentWord.status.in_(statuses))
    return list(db.scalars(query.order_by(ContentWord.id)))


def words_from_level(
    db: Session,
    pack: str,
    statuses: Collection[str],
    start_level: str,
    exclude_ids: Collection[str],
    limit: int,
) -> list[ContentWord]:
    start = select(ContentLevel.order).where(ContentLevel.pack == pack, ContentLevel.id == start_level)
    query = (
        select(ContentWord)
        .join(ContentLevel, ContentLevel.id == ContentWord.level)
        .where(
            ContentWord.pack == pack,
            ContentWord.status.in_(statuses),
            ContentWord.id.not_in(exclude_ids),
            ContentLevel.order >= start.scalar_subquery(),
        )
        .order_by(ContentLevel.order, ContentWord.order, ContentWord.id)
        .limit(limit)
    )
    return list(db.scalars(query))


def visible_unit(db: Session, pack: str, unit_id: str, statuses: Collection[str]) -> ContentUnit | None:
    query = select(ContentUnit).where(
        ContentUnit.pack == pack, ContentUnit.id == unit_id, ContentUnit.status.in_(statuses)
    )
    return db.scalar(query)


def tense_units_from_level(
    db: Session, pack: str, statuses: Collection[str], start_level: str
) -> list[ContentUnit]:
    start = select(ContentLevel.order).where(ContentLevel.pack == pack, ContentLevel.id == start_level)
    query = (
        select(ContentUnit)
        .join(ContentLevel, ContentLevel.id == ContentUnit.level)
        .where(
            ContentUnit.pack == pack,
            ContentUnit.kind == "tense",
            ContentUnit.status.in_(statuses),
            ContentLevel.order >= start.scalar_subquery(),
        )
        .order_by(ContentLevel.order, ContentUnit.order, ContentUnit.id)
    )
    return list(db.scalars(query))


def visible_practice_items(
    db: Session, pack: str, statuses: Collection[str], ids: Collection[str]
) -> list[ContentPracticeItem]:
    query = (
        select(ContentPracticeItem)
        .join(ContentUnit, ContentUnit.id == ContentPracticeItem.unit_id)
        .where(
            ContentPracticeItem.pack == pack,
            ContentPracticeItem.status.in_(statuses),
            ContentPracticeItem.id.in_(ids),
            ContentUnit.status.in_(statuses),
        )
    )
    return list(db.scalars(query))


def practice_index(db: Session, pack: str, statuses: Collection[str]) -> list[tuple[str, str, str, str]]:
    query = (
        select(ContentPracticeItem.id, ContentPracticeItem.level, ContentUnit.kind, ContentPracticeItem.type)
        .join(ContentUnit, ContentUnit.id == ContentPracticeItem.unit_id)
        .join(ContentLevel, ContentLevel.id == ContentPracticeItem.level)
        .where(
            ContentPracticeItem.pack == pack,
            ContentPracticeItem.status.in_(statuses),
            ContentUnit.status.in_(statuses),
        )
        .order_by(ContentLevel.order, ContentPracticeItem.order, ContentPracticeItem.id)
    )
    return [(row.id, row.level, row.kind, row.type) for row in db.execute(query)]
