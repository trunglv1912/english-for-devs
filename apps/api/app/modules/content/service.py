from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.modules.content import loader, repo
from app.modules.content.models import STATUSES, ContentPack
from app.modules.content.schemas import ContentCounts, LevelOut, LevelUnits, SummaryOut, UnitOut

DEFAULT_PACK_DIR = Path(__file__).resolve().parents[5] / "content" / "content"
SHIPPABLE = ("approved",)
PREVIEWABLE = tuple(status for status in STATUSES if status != "retired")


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
