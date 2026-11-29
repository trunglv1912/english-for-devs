from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from fsrs import Card, Rating, Scheduler, State

RatingName = Literal["again", "hard", "good", "easy"]
RATINGS: dict[RatingName, Rating] = {
    "again": Rating.Again,
    "hard": Rating.Hard,
    "good": Rating.Good,
    "easy": Rating.Easy,
}
SCHEDULER = Scheduler(
    desired_retention=0.9,
    learning_steps=(),
    relearning_steps=(),
    maximum_interval=365,
    enable_fuzzing=False,
)


@dataclass(frozen=True)
class CardState:
    due_at: datetime
    state: int
    step: int | None
    stability: float | None
    difficulty: float | None
    last_review_at: datetime | None


def _utc(moment: datetime | None) -> datetime | None:
    return moment.astimezone(UTC) if moment else None


def review(card: CardState, rating: RatingName, now: datetime) -> CardState:
    reviewed, _ = SCHEDULER.review_card(
        Card(
            card_id=0,
            state=State(card.state),
            step=card.step,
            stability=card.stability,
            difficulty=card.difficulty,
            due=card.due_at.astimezone(UTC),
            last_review=_utc(card.last_review_at),
        ),
        RATINGS[rating],
        now.astimezone(UTC),
    )
    return CardState(
        due_at=reviewed.due,
        state=int(reviewed.state),
        step=reviewed.step,
        stability=reviewed.stability,
        difficulty=reviewed.difficulty,
        last_review_at=reviewed.last_review,
    )


def interval_days(stability: float) -> int:
    # WHY: at the desired retention of 0.9 an FSRS interval equals the stability; test_scheduler checks it.
    return min(max(round(stability), 1), SCHEDULER.maximum_interval)


def preview(card: CardState, now: datetime) -> dict[RatingName, int]:
    return {rating: (review(card, rating, now).due_at - now).days for rating in RATINGS}
