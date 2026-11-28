import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.modules.content import service as content
from tests.conftest import client_with
from tests.support import production, sign_in

MANIFEST = json.loads((content.DEFAULT_PACK_DIR / "manifest.json").read_text())
COUNTS = {
    key: MANIFEST["counts"][key] for key in ("levels", "units", "practice_items", "words", "placement_items")
}


@pytest.fixture
def seeded(db: Session, clock: FixedClock) -> dict[str, int]:
    return content.seed(db, content.DEFAULT_PACK_DIR, clock.now())


def test_p0_seed_counts_match_the_manifest(seeded: dict[str, int]) -> None:
    assert seeded == COUNTS


def test_p0_seed_is_idempotent(db: Session, clock: FixedClock, seeded: dict[str, int]) -> None:
    again = content.seed(db, content.DEFAULT_PACK_DIR, clock.now())

    assert again == seeded
    assert db.scalar(text("SELECT count(*) FROM content_units")) == COUNTS["units"]
    assert db.scalar(text("SELECT count(*) FROM content_packs")) == 1


def test_seed_refuses_a_pack_whose_counts_disagree(db: Session, clock: FixedClock, tmp_path: Path) -> None:
    pack = shutil.copytree(content.DEFAULT_PACK_DIR, tmp_path / "pack")
    manifest = {**MANIFEST, "counts": {**MANIFEST["counts"], "units": 53}}
    (pack / "manifest.json").write_text(json.dumps(manifest))

    with pytest.raises(ValueError, match="do not match manifest"):
        content.seed(db, pack, clock.now())
    db.rollback()
    assert db.scalar(text("SELECT count(*) FROM content_units")) == 0


@pytest.mark.usefixtures("seeded")
def test_br14_seed_refuses_a_pack_that_drops_loaded_items(
    db: Session, clock: FixedClock, tmp_path: Path
) -> None:
    pack = shutil.copytree(content.DEFAULT_PACK_DIR, tmp_path / "pack")
    words = json.loads((pack / "words.json").read_text())
    (pack / "words.json").write_text(json.dumps(words[1:]))
    manifest = {**MANIFEST, "counts": {**MANIFEST["counts"], "words": COUNTS["words"] - 1}}
    (pack / "manifest.json").write_text(json.dumps(manifest))

    with pytest.raises(ValueError, match=f"drops 1 loaded item.*{words[0]['id']}.*retire"):
        content.seed(db, pack, clock.now())
    db.rollback()
    assert db.scalar(text("SELECT count(*) FROM content_words")) == COUNTS["words"]


@pytest.mark.usefixtures("seeded")
def test_seed_refuses_a_second_pack_such_as_a_rename(db: Session, clock: FixedClock, tmp_path: Path) -> None:
    pack = shutil.copytree(content.DEFAULT_PACK_DIR, tmp_path / "pack")
    (pack / "manifest.json").write_text(json.dumps({**MANIFEST, "pack": "software-v2"}))

    with pytest.raises(ValueError, match=r"holds pack software;.* one pack at a time"):
        content.seed(db, pack, clock.now())
    db.rollback()
    assert db.scalars(text("SELECT DISTINCT pack FROM content_units")).all() == ["software"]
    assert db.scalars(text("SELECT pack FROM content_packs")).all() == ["software"]


@pytest.mark.usefixtures("seeded")
def test_unit_of_an_older_pack_is_not_served(learner: TestClient, db: Session) -> None:
    db.execute(
        text(
            "INSERT INTO content_packs (pack, version, status, loaded_at, manifest) "
            "VALUES ('legacy', '0', 'draft', now() - interval '1 day', '{}');"
            'INSERT INTO content_levels (id, pack, "order", status, version, body) '
            "VALUES ('L1', 'legacy', 1, 'draft', 1, '{}');"
            'INSERT INTO content_units (id, pack, level, kind, "order", status, version, body) '
            "VALUES ('L1-T-01', 'legacy', 'L1', 'tense', 1, 'draft', 1, '{}')"
        )
    )
    db.commit()

    assert learner.get("/api/content/units/L1-T-01").status_code == 404
    assert learner.get("/api/content/units/A1-T-01").status_code == 200


@pytest.mark.usefixtures("seeded")
def test_p0_summary_returns_the_pack_counts(learner: TestClient) -> None:
    summary = learner.get("/api/content/summary").json()

    assert summary == {"pack": "software", "version": "0.1.0", "status": "draft", "counts": COUNTS}


@pytest.mark.usefixtures("seeded")
def test_levels_list_units_by_kind(learner: TestClient) -> None:
    levels = learner.get("/api/content/levels").json()

    assert [level["id"] for level in levels] == ["A1", "A2", "B1", "B2", "C1"]
    assert levels[0]["unit_ids"]["tense"][0] == "A1-T-01"
    assert (
        sum(len(lv["unit_ids"]["tense"]) + len(lv["unit_ids"]["pattern"]) for lv in levels) == COUNTS["units"]
    )


@pytest.mark.usefixtures("seeded")
def test_unit_returns_its_body(learner: TestClient) -> None:
    unit = learner.get("/api/content/units/A1-T-01").json()

    assert (unit["level"], unit["kind"], unit["body"]["title"]) == ("A1", "tense", "Present Simple: be")
    assert learner.get("/api/content/units/Z9-T-99").status_code == 404


def test_content_needs_a_session(client: TestClient, seeded: dict[str, int]) -> None:
    assert client.get("/api/content/summary").status_code == 401


@pytest.mark.usefixtures("seeded")
def test_br14_retired_items_are_hidden(learner: TestClient, db: Session) -> None:
    db.execute(text("UPDATE content_units SET status = 'retired' WHERE id = 'A1-T-01'"))
    db.commit()

    assert learner.get("/api/content/units/A1-T-01").status_code == 404
    assert learner.get("/api/content/summary").json()["counts"]["units"] == COUNTS["units"] - 1


def test_br14_production_shows_only_approved_items(
    container: Container, db: Session, seeded: dict[str, int]
) -> None:
    db.execute(text("UPDATE content_units SET status = 'approved' WHERE id = 'A1-T-02'"))
    db.execute(text("UPDATE content_levels SET status = 'approved' WHERE id = 'A1'"))
    db.commit()
    sender = MemorySender()
    client = client_with(container, production(), FixedClock(), sender, base_url="https://testserver")
    sign_in(client, db, sender)

    counts = client.get("/api/content/summary").json()["counts"]

    assert counts == {"levels": 1, "units": 1, "practice_items": 0, "words": 0, "placement_items": 0}
    assert client.get("/api/content/units/A1-T-01").status_code == 404
    assert client.get("/api/content/units/A1-T-02").status_code == 200
    assert client.get("/api/content/levels").json()[0]["unit_ids"] == {"tense": ["A1-T-02"], "pattern": []}
