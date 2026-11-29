import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock
from app.modules.content import service as content

PATH_LEVELS = ["A2"] * 5 + ["B1"] * 6 + ["B2"] * 7 + ["C1"] * 3


@pytest.fixture(autouse=True)
def _seeded(db: Session, clock: FixedClock) -> None:
    content.seed(db, content.DEFAULT_PACK_DIR, clock.now())


def test_br27_tense_units_run_from_the_start_level_in_level_then_unit_order(db: Session) -> None:
    units = content.tense_units(db, content.catalog(db, False))

    assert [unit.level for unit in units] == PATH_LEVELS
    assert [unit.id for unit in units[:6]] == [
        "A2-T-01",
        "A2-T-02",
        "A2-T-03",
        "A2-T-04",
        "A2-T-05",
        "B1-T-01",
    ]
    assert units[-1].id == "C1-T-03"


def test_unit_carries_the_lesson_fields(db: Session) -> None:
    unit = content.unit_of(db, content.catalog(db, False), "A2-T-01")

    assert unit is not None
    assert (unit.id, unit.level, unit.title) == ("A2-T-01", "A2", "Past Simple: regular and irregular")
    assert all((unit.rule_en, unit.rule_vi, unit.goal, unit.use, unit.form, unit.examples))
    assert all(isinstance(mistake, content.Mistake) and mistake.right for mistake in unit.mistakes)
    assert unit.practice_ids == ("A2-T-01-P01", "A2-T-01-P02", "A2-T-01-P03")
    assert unit.pairs == ()


def test_items_come_in_the_given_order_with_their_answers(db: Session) -> None:
    items = content.items(db, content.catalog(db, False), ["A2-T-01-P03", "missing", "A2-T-01-P01"])

    assert [item.id for item in items] == ["A2-T-01-P03", "A2-T-01-P01"]
    rewrite, choose = items
    assert (rewrite.type, rewrite.source, rewrite.options, rewrite.audience) == (
        "rewrite",
        "Yesterday I deploy the new version.",
        (),
        None,
    )
    assert rewrite.accept == ("I deployed the new version yesterday.",)
    assert (choose.type, choose.options, choose.answer, choose.version) == (
        "choose",
        ("ship", "shipped", "have shipped"),
        "shipped",
        1,
    )
    assert choose.explain_vi


def test_br14_production_sees_only_approved_units_and_items(db: Session) -> None:
    db.execute(text("UPDATE content_units SET status = 'approved' WHERE id IN ('A2-T-02', 'B1-T-01')"))
    db.execute(text("UPDATE content_practice_items SET status = 'approved' WHERE id = 'A2-T-02-P01'"))
    db.commit()
    production = content.catalog(db, True)

    assert [unit.id for unit in content.tense_units(db, production)] == ["A2-T-02", "B1-T-01"]
    assert content.unit_of(db, production, "A2-T-01") is None
    assert [item.id for item in content.items(db, production, ["A2-T-02-P01", "A2-T-02-P02"])] == [
        "A2-T-02-P01"
    ]


def test_retired_units_and_items_are_hidden(db: Session) -> None:
    db.execute(text("UPDATE content_units SET status = 'retired' WHERE id = 'A2-T-01'"))
    db.execute(text("UPDATE content_practice_items SET status = 'retired' WHERE id = 'A2-T-02-P01'"))
    db.commit()
    preview = content.catalog(db, False)

    assert "A2-T-01" not in [unit.id for unit in content.tense_units(db, preview)]
    assert content.items(db, preview, ["A2-T-02-P01"]) == []


def test_without_a_pack_there_are_no_units_or_items(db: Session) -> None:
    db.execute(text("TRUNCATE content_packs CASCADE"))
    db.commit()
    empty = content.catalog(db, False)

    assert content.tense_units(db, empty) == []
    assert content.unit_of(db, empty, "A2-T-01") is None
    assert content.items(db, empty, ["A2-T-01-P01"]) == []
