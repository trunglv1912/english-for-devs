import json
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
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


def _upsert(db: Session, model: type[ContentItem], rows: list[Item]) -> int:
    if rows:
        query = insert(model).values(rows)
        columns = {key: query.excluded[key] for key in rows[0] if key != "id"}
        db.execute(query.on_conflict_do_update(index_elements=["id"], set_=columns))
    return len(rows)


def _refuse_dropped(db: Session, pack: str, tables: dict[str, tuple[type[ContentItem], list[Item]]]) -> None:
    dropped = sorted(
        item_id
        for model, rows in tables.values()
        for item_id in set(db.scalars(select(model.id).where(model.pack == pack)))
        - {row["id"] for row in rows}
    )
    if dropped:
        raise ValueError(
            f"pack {pack} drops {len(dropped)} loaded items ({', '.join(dropped[:5])}): retire them instead"
        )


def _expect(counts: dict[str, int], manifest: Item) -> None:
    expected = {key: manifest["counts"][key] for key in counts}
    if counts != expected:
        raise ValueError(f"pack counts {counts} do not match manifest {expected}")


def load(db: Session, directory: Path, now: datetime) -> dict[str, int]:
    manifest = _read(directory, "manifest.json")
    pack, status = manifest["pack"], manifest["status"]
    others = sorted(db.scalars(select(ContentPack.pack).where(ContentPack.pack != pack)))
    if others:
        raise ValueError(
            f"database holds pack {', '.join(others)}; one pack at a time in P0: "
            f"reset the content tables before loading {pack}"
        )
    db.execute(
        insert(ContentPack)
        .values(pack=pack, version=manifest["version"], status=status, loaded_at=now, manifest=manifest)
        .on_conflict_do_update(
            index_elements=["pack"],
            set_={"version": manifest["version"], "status": status, "loaded_at": now, "manifest": manifest},
        )
    )

    def rows(name: str, *columns: str) -> list[Item]:
        return [
            _row(item, pack, status, index, **{column: item[column] for column in columns})
            for index, item in enumerate(_read(directory, name), start=1)
        ]

    tables: dict[str, tuple[type[ContentItem], list[Item]]] = {
        "levels": (ContentLevel, rows("levels.json")),
        "units": (ContentUnit, rows("units.json", "level", "kind")),
        "practice_items": (ContentPracticeItem, rows("practice.json", "level", "unit_id", "type")),
        "words": (ContentWord, rows("words.json", "level", "topic")),
        "placement_items": (ContentPlacementItem, rows("placement.json", "level", "type")),
    }
    _refuse_dropped(db, pack, tables)
    counts = {name: _upsert(db, model, items) for name, (model, items) in tables.items()}
    _expect(counts, manifest)
    db.commit()
    return counts
