import json
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.db import Base
from app.modules.content.models import (
    ContentLevel,
    ContentPack,
    ContentPlacementItem,
    ContentPracticeItem,
    ContentUnit,
    ContentWord,
)

Item = dict[str, Any]


def _read(directory: Path, name: str) -> Any:
    return json.loads((directory / name).read_text(encoding="utf-8"))


def _row(item: Item, pack: str, status: str, order: int, **columns: Any) -> Item:
    return {
        "id": item["id"],
        "pack": pack,
        "order": item.get("order", order),
        "status": item.get("status", status),
        "version": item.get("version", 1),
        "body": item,
        **columns,
    }


def _upsert(db: Session, model: type[Base], rows: list[Item]) -> int:
    if rows:
        query = insert(model).values(rows)
        columns = {key: query.excluded[key] for key in rows[0] if key != "id"}
        db.execute(query.on_conflict_do_update(index_elements=["id"], set_=columns))
    return len(rows)


def _expect(counts: dict[str, int], manifest: Item) -> None:
    expected = {key: manifest["counts"][key] for key in counts}
    if counts != expected:
        raise ValueError(f"pack counts {counts} do not match manifest {expected}")


def load(db: Session, directory: Path, now: datetime) -> dict[str, int]:
    manifest = _read(directory, "manifest.json")
    pack, status = manifest["pack"], manifest["status"]
    db.execute(
        insert(ContentPack)
        .values(pack=pack, version=manifest["version"], status=status, loaded_at=now, manifest=manifest)
        .on_conflict_do_update(
            index_elements=["pack"],
            set_={"version": manifest["version"], "status": status, "loaded_at": now, "manifest": manifest},
        )
    )

    def rows(name: str, **columns: str) -> list[Item]:
        return [
            _row(item, pack, status, index, **{column: item[key] for column, key in columns.items()})
            for index, item in enumerate(_read(directory, name), start=1)
        ]

    counts = {
        "levels": _upsert(db, ContentLevel, rows("levels.json")),
        "units": _upsert(db, ContentUnit, rows("units.json", level="level", kind="kind")),
        "practice_items": _upsert(
            db, ContentPracticeItem, rows("practice.json", level="level", unit_id="unit_id", type="type")
        ),
        "words": _upsert(db, ContentWord, rows("words.json", level="level", topic="topic")),
        "placement_items": _upsert(
            db, ContentPlacementItem, rows("placement.json", level="level", type="type")
        ),
    }
    _expect(counts, manifest)
    db.commit()
    return counts
