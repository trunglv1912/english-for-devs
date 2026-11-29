from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.modules.content.service import IndexEntry
from app.modules.practice import sets
from app.modules.practice.sets import FirstTry, Turn

NOW = datetime(2026, 11, 28, 20, tzinfo=UTC)
TYPES = ("choose", "fill", "rewrite", "speak")


def entry(item_id: str, item_type: str = "choose", level: str = "B1", kind: str = "tense") -> IndexEntry:
    return IndexEntry(id=item_id, level=level, unit_kind=kind, type=item_type)


def tried(item_id: str, outcome: str = "right", days_ago: int = 1) -> FirstTry:
    return FirstTry(item_id=item_id, outcome=outcome, answered_at=NOW - timedelta(days=days_ago))


pools_of_entries = st.lists(
    st.tuples(st.integers(min_value=0, max_value=99), st.sampled_from(TYPES)),
    max_size=30,
    unique_by=lambda pair: pair[0],
).map(lambda pairs: [entry(f"I{number:02}", item_type) for number, item_type in pairs])


def test_br30_a_level_needs_seven_items_for_a_set() -> None:
    index = [entry(f"A{n}", level="A1") for n in range(7)] + [entry(f"C{n}", level="C1") for n in range(6)]

    assert list(sets.pools(index)) == ["A1"]


@pytest.mark.parametrize(("questions", "minutes"), [(1, 2), (3, 2), (7, 4), (10, 5)])
def test_br30_minutes_are_half_the_questions_at_least_two(questions: int, minutes: int) -> None:
    assert sets.minutes(questions) == minutes


def test_br30_arrange_deals_the_types_in_turn() -> None:
    entries = [entry("R1", "rewrite"), entry("F1", "fill"), entry("R2", "rewrite"), entry("C1", "choose")]
    entries.append(entry("S1", "speak"))

    assert [item.id for item in sets.arrange(entries)] == ["C1", "F1", "R1", "S1", "R2"]


def test_br30_pick_takes_untried_items_then_the_longest_unseen() -> None:
    pool = [entry(item_id) for item_id in ("P1", "P2", "P3", "P4")]
    tries = {"P1": tried("P1", days_ago=2), "P3": tried("P3", days_ago=9)}

    assert [item.id for item in sets.pick(pool, tries, 3)] == ["P2", "P4", "P3"]


def test_br31_missed_takes_visible_wrong_first_tries_oldest_first() -> None:
    visible = {item_id: entry(item_id) for item_id in ("M1", "M2", "M3")}
    tries = {
        "M1": tried("M1", "wrong", days_ago=1),
        "M2": tried("M2", "wrong", days_ago=5),
        "M3": tried("M3", "right", days_ago=3),
        "GONE": tried("GONE", "wrong", days_ago=9),
    }

    assert [item.id for item in sets.missed(tries, visible)] == ["M2", "M1"]


def test_br31_missed_holds_at_most_ten() -> None:
    visible = {f"M{n:02}": entry(f"M{n:02}") for n in range(12)}
    tries = {item_id: tried(item_id, "wrong", days_ago=20 - n) for n, item_id in enumerate(visible)}

    assert [item.id for item in sets.missed(tries, visible)] == [f"M{n:02}" for n in range(10)]


def test_br30_queue_returns_wrong_first_tries_once_after_the_last_new_one() -> None:
    ids = ["Q1", "Q2", "Q3"]

    assert sets.queue(ids, {"Q1": "wrong"}, {}, returns=True) == Turn("Q2", 1)
    assert sets.queue(ids, {"Q1": "wrong", "Q2": "right", "Q3": "check"}, {}, returns=True) == Turn("Q3", 1)
    assert sets.queue(ids, {"Q1": "wrong", "Q2": "right", "Q3": "wrong"}, {}, returns=True) == Turn("Q1", 2)
    assert sets.queue(
        ids, {"Q1": "wrong", "Q2": "right", "Q3": "wrong"}, {"Q1": "wrong"}, returns=True
    ) == Turn("Q3", 2)
    assert (
        sets.queue(ids, {"Q1": "wrong", "Q2": "right", "Q3": "wrong"}, {"Q1": "wrong", "Q3": "also"}, True)
        is None
    )


def test_br28_a_unit_run_never_returns_a_question() -> None:
    assert sets.queue(["Q1"], {"Q1": "wrong"}, {}, returns=False) is None


@given(pool=pools_of_entries, size=st.integers(min_value=0, max_value=12), data=st.data())
def test_br30_pick_size_uniqueness_and_type_rotation(
    pool: list[IndexEntry], size: int, data: st.DataObject
) -> None:
    tried_ids = data.draw(
        st.sets(st.sampled_from([item.id for item in pool])) if pool else st.just(set[str]())
    )
    tries = {item_id: tried(item_id, days_ago=int(item_id[1:]) % 59) for item_id in tried_ids}

    picked = sets.pick(pool, tries, size)

    assert len(picked) == min(size, len(pool))
    assert len({item.id for item in picked}) == len(picked)
    for index in range(1, len(picked)):
        rest = {item.type for item in picked[index:]}
        if picked[index].type == picked[index - 1].type:
            assert rest == {picked[index].type}


@given(
    count=st.integers(min_value=1, max_value=10),
    outcomes=st.lists(st.sampled_from(["right", "also", "wrong"]), min_size=20, max_size=20),
)
def test_br30_every_set_run_ends_and_returns_only_wrong_first_tries(count: int, outcomes: list[str]) -> None:
    ids = [f"Q{n}" for n in range(count)]
    first: dict[str, str] = {}
    second: dict[str, str] = {}
    asked: list[Turn] = []
    while (turn := sets.queue(ids, first, second, returns=True)) is not None:
        assert len(asked) < 2 * count
        (first if turn.attempt_no == 1 else second)[turn.item_id] = outcomes[len(asked)]
        asked.append(turn)

    assert [turn.item_id for turn in asked if turn.attempt_no == 1] == ids
    assert [turn.item_id for turn in asked if turn.attempt_no == 2] == sets.returned(ids, first)
    assert all(turn.attempt_no == 2 for turn in asked[count:])
    assert sum(outcome in ("right", "also") for outcome in first.values()) <= count
    assert len(asked) <= 2 * count
