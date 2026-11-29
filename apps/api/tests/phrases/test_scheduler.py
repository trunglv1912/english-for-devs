from datetime import UTC, datetime, timedelta

from hypothesis import given
from hypothesis import strategies as st

from app.modules.phrases import scheduler
from app.modules.phrases.scheduler import RATINGS, CardState, RatingName

NOW = datetime(2026, 11, 28, 14, 30, tzinfo=UTC)
NEW = CardState(due_at=NOW, state=1, step=None, stability=None, difficulty=None, last_review_at=None)
ratings = st.sampled_from(list(RATINGS))
history = st.lists(st.tuples(ratings, st.integers(min_value=0, max_value=400)), max_size=12)


def replay(steps: list[tuple[RatingName, int]]) -> tuple[CardState, datetime]:
    state, now = NEW, NOW
    for rating, wait_days in steps:
        state = scheduler.review(state, rating, now)
        now = max(now, state.due_at) + timedelta(days=wait_days)
    return state, now


def test_q5_ac04_3_a_new_card_goes_to_1_1_2_8_days_in_review_state() -> None:
    assert scheduler.preview(NEW, NOW) == {"again": 1, "hard": 1, "good": 2, "easy": 8}
    assert {scheduler.review(NEW, rating, NOW).state for rating in RATINGS} == {2}


@given(steps=history, rating=ratings)
def test_ac04_3_br20_each_rating_schedules_what_preview_said(
    steps: list[tuple[RatingName, int]], rating: RatingName
) -> None:
    state, now = replay(steps)

    reviewed = scheduler.review(state, rating, now)

    assert reviewed.due_at - now == timedelta(days=scheduler.preview(state, now)[rating])
    assert 1 <= (reviewed.due_at - now).days <= 365
    assert reviewed.last_review_at == now


@given(steps=history)
def test_br20_intervals_are_whole_days_and_grow_with_the_rating(steps: list[tuple[RatingName, int]]) -> None:
    state, now = replay(steps)

    intervals = scheduler.preview(state, now)

    assert intervals["again"] <= intervals["hard"] <= intervals["good"] <= intervals["easy"]


@given(steps=history, rating=ratings)
def test_ac01_4_br33_the_interval_follows_from_the_kept_stability(
    steps: list[tuple[RatingName, int]], rating: RatingName
) -> None:
    state, now = replay(steps)

    reviewed = scheduler.review(state, rating, now)

    assert reviewed.stability is not None
    assert scheduler.interval_days(reviewed.stability) == (reviewed.due_at - now).days
