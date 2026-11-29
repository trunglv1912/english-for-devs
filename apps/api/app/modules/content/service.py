from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.modules.content import loader, repo
from app.modules.content.models import STATUSES, ContentPack, ContentPracticeItem, ContentUnit, ContentWord
from app.modules.content.schemas import ContentCounts, LevelOut, LevelUnits, SummaryOut, UnitOut

DEFAULT_PACK_DIR = Path(__file__).resolve().parents[5] / "content" / "content"
SHIPPABLE = ("approved",)
PREVIEWABLE = tuple(status for status in STATUSES if status != "retired")
START_LEVEL = "A2"


@dataclass(frozen=True)
class Word:
    id: str
    level: str
    topic: str
    term: str
    pos: str
    meaning_vi: str
    example: str
    collocations: tuple[str, ...]
    register: str


@dataclass(frozen=True)
class Mistake:
    wrong: str
    right: str
    why_vi: str


@dataclass(frozen=True)
class Pair:
    teammate: str
    client: str


@dataclass(frozen=True)
class Unit:
    id: str
    level: str
    title: str
    goal: str
    rule_en: str
    rule_vi: str
    form: tuple[str, ...]
    examples: tuple[str, ...]
    mistakes: tuple[Mistake, ...]
    pairs: tuple[Pair, ...]
    use: str
    practice_ids: tuple[str, ...]


@dataclass(frozen=True)
class Item:
    id: str
    unit_id: str
    version: int
    type: str
    prompt: str
    source: str | None
    options: tuple[str, ...]
    audience: str | None
    answer: str
    accept: tuple[str, ...]
    explain_vi: str


@dataclass(frozen=True)
class IndexEntry:
    id: str
    level: str
    unit_kind: str
    type: str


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
        level=row.level,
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


def all_words(db: Session, catalog: Catalog, limit: int) -> list[Word]:
    if catalog.pack is None:
        return []
    return [_word(row) for row in repo.words_in_order(db, catalog.pack, catalog.statuses, limit)]


def new_words(db: Session, catalog: Catalog, exclude_ids: Collection[str], limit: int) -> list[Word]:
    if catalog.pack is None or limit <= 0:
        return []
    rows = repo.words_from_level(db, catalog.pack, catalog.statuses, START_LEVEL, exclude_ids, limit)
    return [_word(row) for row in rows]


def _unit(row: ContentUnit) -> Unit:
    body = row.body
    return Unit(
        id=row.id,
        level=row.level,
        title=body["title"],
        goal=body["goal"],
        rule_en=body["rule_en"],
        rule_vi=body["rule_vi"],
        form=tuple(body["form"]),
        examples=tuple(body["examples"]),
        mistakes=tuple(Mistake(**mistake) for mistake in body["common_mistakes"]),
        pairs=tuple(Pair(**pair) for pair in body.get("pairs", [])),
        use=body["use_in_real_writing"],
        practice_ids=tuple(body["practice_ids"]),
    )


def _item(row: ContentPracticeItem) -> Item:
    body = row.body
    return Item(
        id=row.id,
        unit_id=row.unit_id,
        version=row.version,
        type=row.type,
        prompt=body["prompt"],
        source=body.get("source"),
        options=tuple(body.get("options", [])),
        audience=body.get("audience"),
        answer=body["answer"],
        accept=tuple(body["accept"]),
        explain_vi=body["explain_vi"],
    )


def tense_units(db: Session, catalog: Catalog) -> list[Unit]:
    if catalog.pack is None:
        return []
    return [
        _unit(row) for row in repo.tense_units_from_level(db, catalog.pack, catalog.statuses, START_LEVEL)
    ]


def unit_of(db: Session, catalog: Catalog, unit_id: str) -> Unit | None:
    row = repo.visible_unit(db, catalog.pack, unit_id, catalog.statuses) if catalog.pack else None
    return _unit(row) if row else None


def items(db: Session, catalog: Catalog, ids: Sequence[str]) -> list[Item]:
    if catalog.pack is None or not ids:
        return []
    found = {
        row.id: _item(row) for row in repo.visible_practice_items(db, catalog.pack, catalog.statuses, ids)
    }
    return [found[item_id] for item_id in ids if item_id in found]


def practice_index(db: Session, catalog: Catalog) -> list[IndexEntry]:
    if catalog.pack is None:
        return []
    return [IndexEntry(*row) for row in repo.practice_index(db, catalog.pack, catalog.statuses)]
