import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock
from app.modules.content import service as content


@pytest.fixture(autouse=True)
def _seeded(db: Session, clock: FixedClock) -> None:
    content.seed(db, content.DEFAULT_PACK_DIR, clock.now())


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
