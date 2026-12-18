import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock
from app.core.config import CONTENT_DIR
from app.modules.content import service as content


@pytest.fixture(autouse=True)
def _seeded(db: Session, clock: FixedClock) -> None:
    content.seed(db, CONTENT_DIR, clock.now())


def test_br25_new_words_start_at_a2_in_order_and_never_go_lower(db: Session) -> None:
    first = content.new_words(db, content.catalog(db, False), exclude_ids=[], limit=20)

    assert [word.id for word in first[:3]] == ["A2-W-T1-01", "A2-W-T1-02", "A2-W-T1-03"]
    assert [word.id[:2] for word in first] == ["A2"] * 16 + ["B1"] * 4
    everything = content.new_words(db, content.catalog(db, False), exclude_ids=[], limit=200)
    assert "A1" not in {word.id[:2] for word in everything}


def test_br25_new_words_skip_the_excluded_ids(db: Session) -> None:
    taken = [word.id for word in content.new_words(db, content.catalog(db, False), exclude_ids=[], limit=15)]

    rest = content.new_words(db, content.catalog(db, False), exclude_ids=taken, limit=2)

    assert [word.id for word in rest] == ["A2-W-T2-08", "B1-W-T1-01"]


def test_words_returns_the_card_fields_of_visible_words(db: Session) -> None:
    words = content.words(db, content.catalog(db, False), ids=["A2-W-T2-01", "missing"])

    assert words == {
        "A2-W-T2-01": content.Word(
            id="A2-W-T2-01",
            level="A2",
            topic="Meetings",
            term="agenda",
            pos="noun",
            meaning_vi="chương trình họp",
            example="I'll share the agenda.",
            collocations=("share the agenda", "on the agenda"),
            register="neutral",
        )
    }


def test_br25_words_come_in_level_order_then_pack_order(db: Session) -> None:
    preview = content.catalog(db, False)

    found = content.words(db, preview, ["B1-W-T1-01", "A1-W-T1-02", "A2-W-T1-01", "A1-W-T1-01"])

    assert list(found) == ["A1-W-T1-01", "A1-W-T1-02", "A2-W-T1-01", "B1-W-T1-01"]


def test_br14_production_sees_only_approved_words(db: Session) -> None:
    db.execute(text("UPDATE content_words SET status = 'approved' WHERE id IN ('A2-W-T1-02', 'A1-W-T1-01')"))
    db.execute(text("UPDATE content_words SET status = 'retired' WHERE id = 'A2-W-T1-03'"))
    db.commit()

    production = content.new_words(db, content.catalog(db, True), exclude_ids=[], limit=10)
    preview = content.word_ids(db, content.catalog(db, False))

    assert [word.id for word in production] == ["A2-W-T1-02"]
    assert content.word_ids(db, content.catalog(db, True)) == ["A1-W-T1-01", "A2-W-T1-02"]
    assert "A2-W-T1-03" not in preview
    assert content.words(db, content.catalog(db, True), ids=["A2-W-T1-01"]) == {}


def test_without_a_pack_there_are_no_words(db: Session) -> None:
    db.execute(text("TRUNCATE content_packs CASCADE"))
    db.commit()

    assert content.new_words(db, content.catalog(db, False), exclude_ids=[], limit=10) == []
    assert content.word_ids(db, content.catalog(db, False)) == []
    assert content.all_words(db, content.catalog(db, False), limit=10) == []


def test_ac04_4_all_words_list_the_pack_in_level_then_pack_order(db: Session) -> None:
    found = content.all_words(db, content.catalog(db, False), limit=300)

    assert len(found) == 96
    assert [word.id for word in found[:2]] == ["A1-W-T1-01", "A1-W-T1-02"]
    assert [word.id for word in found[15:17]] == ["A1-W-T2-08", "A2-W-T1-01"]
    assert found[-1].id == "C1-W-T2-08"
    assert list(dict.fromkeys(word.topic for word in found))[:3] == [
        "Team and roles",
        "Daily work",
        "Bugs and testing",
    ]
    assert {word.level for word in found} == {"A1", "A2", "B1", "B2", "C1"}


def test_ac04_4_all_words_stop_at_the_limit(db: Session) -> None:
    assert [word.id for word in content.all_words(db, content.catalog(db, False), limit=3)] == [
        "A1-W-T1-01",
        "A1-W-T1-02",
        "A1-W-T1-03",
    ]


def test_br14_all_words_hide_what_the_catalog_hides(db: Session) -> None:
    db.execute(text("UPDATE content_words SET status = 'approved' WHERE id = 'B1-W-T1-01'"))
    db.execute(text("UPDATE content_words SET status = 'retired' WHERE id = 'A1-W-T1-01'"))
    db.commit()

    production = content.all_words(db, content.catalog(db, True), limit=300)
    preview = content.all_words(db, content.catalog(db, False), limit=300)

    assert [word.id for word in production] == ["B1-W-T1-01"]
    assert len(preview) == 95
