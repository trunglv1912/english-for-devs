from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.modules.content import loader, repo
from app.modules.content.models import STATUSES, ContentPack, ContentWord
from app.modules.content.schemas import ContentCounts, LevelOut, LevelUnits, SummaryOut, UnitOut

DEFAULT_PACK_DIR = Path(__file__).resolve().parents[5] / "content" / "content"
SHIPPABLE = ("approved",)
PREVIEWABLE = tuple(status for status in STATUSES if status != "retired")
START_LEVEL = "A2"


@dataclass(frozen=True)
class Word:
    id: str
    topic: str
    term: str
    pos: str
    meaning_vi: str
    example: str
    collocations: tuple[str, ...]
    register: str


def visible_statuses(is_production: bool) -> tuple[str, ...]:
    return SHIPPABLE if is_production else PREVIEWABLE


def seed(db: Session, directory: Path, now: datetime) -> dict[str, int]:
    return loader.load(db, directory, now)


def _pack_or_404(db: Session) -> ContentPack:
    pack = repo.latest_pack(db)
    if pack is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "no content pack loaded")
    return pack


def summary(db: Session, is_production: bool) -> SummaryOut:
    pack = _pack_or_404(db)
    counts = repo.count_visible(db, pack.pack, visible_statuses(is_production))
    return SummaryOut(
        pack=pack.pack, version=pack.version, status=pack.status, counts=ContentCounts(**counts)
    )


def levels(db: Session, is_production: bool) -> list[LevelOut]:
    pack, statuses = _pack_or_404(db).pack, visible_statuses(is_production)
    units = repo.visible_units(db, pack, statuses)
    return [
        LevelOut(
            id=level.id,
            order=level.order,
            name=level.body["name"],
            cando=level.body["cando"],
            unit_ids=LevelUnits(
                tense=[unit.id for unit in units if unit.level == level.id and unit.kind == "tense"],
                pattern=[unit.id for unit in units if unit.level == level.id and unit.kind == "pattern"],
            ),
        )
        for level in repo.visible_levels(db, pack, statuses)
    ]


def unit(db: Session, unit_id: str, is_production: bool) -> UnitOut:
    row = repo.visible_unit(db, _pack_or_404(db).pack, unit_id, visible_statuses(is_production))
    if row is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "unit not found")
    return UnitOut.model_validate(row)


def _word(row: ContentWord) -> Word:
    body = row.body
    return Word(
        id=row.id,
        topic=row.topic,
        term=body["term"],
        pos=body["pos"],
        meaning_vi=body["meaning_vi"],
        example=body["example"],
        collocations=tuple(body["collocations"]),
        register=body["register"],
    )


@dataclass(frozen=True)
class Catalog:
    pack: str | None
    statuses: tuple[str, ...]


def catalog(db: Session, is_production: bool) -> Catalog:
    pack = repo.latest_pack(db)
    return Catalog(pack=pack.pack if pack else None, statuses=visible_statuses(is_production))


def words(db: Session, catalog: Catalog, ids: Collection[str]) -> dict[str, Word]:
    if catalog.pack is None or not ids:
        return {}
    return {row.id: _word(row) for row in repo.visible_words(db, catalog.pack, catalog.statuses, ids)}


def word_ids(db: Session, catalog: Catalog) -> list[str]:
    return repo.visible_word_ids(db, catalog.pack, catalog.statuses) if catalog.pack else []


def new_words(db: Session, catalog: Catalog, exclude_ids: Collection[str], limit: int) -> list[Word]:
    if catalog.pack is None or limit <= 0:
        return []
    rows = repo.words_from_level(db, catalog.pack, catalog.statuses, START_LEVEL, exclude_ids, limit)
    return [_word(row) for row in rows]
