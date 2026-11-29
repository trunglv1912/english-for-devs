import uuid
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.modules.content import service as content
from app.modules.phrases import repo, scheduler
from app.modules.phrases.models import SrsCard, SrsReview
from app.modules.phrases.schemas import (
    Card,
    Intervals,
    ReviewIn,
    SummaryMiss,
    SummaryTopic,
    WarmUpOut,
    WarmUpSummary,
)

QUEUE_LIMIT = 40
WORD = "word"
AGAIN = 1
RATING_VALUES = {name: value for value, name in enumerate(scheduler.RATINGS, start=1)}
STRENGTH_LIMITS = (1, 3, 7, 21)
TOPICS_SHOWN = 2


@dataclass(frozen=True)
class QueuePreview:
    due_total: int
    due: int
    fresh: int
    topics: list[str]

    @property
    def count(self) -> int:
        return self.due + self.fresh


@dataclass(frozen=True)
class Progress:
    total: int
    done: int

    @property
    def remaining(self) -> int:
        return self.total - self.done


@dataclass(frozen=True)
class _Plan:
    due_total: int
    due: list[SrsCard]
    fresh: list[content.Word]


def most_common(names: Sequence[str], limit: int | None = None) -> list[str]:
    counts = Counter(names)
    return sorted(counts, key=lambda name: (-counts[name], names.index(name)))[:limit]


def _plan(
    db: Session, user_id: uuid.UUID, is_production: bool, day: date, until: datetime, new_per_day: int
) -> _Plan:
    visible = content.word_ids(db, is_production)
    due_total = repo.count_due(db, user_id, visible, until)
    due = repo.cards_due(db, user_id, visible, until, QUEUE_LIMIT)
    allowed = (
        0
        if due_total > QUEUE_LIMIT
        else min(QUEUE_LIMIT - due_total, new_per_day - repo.count_introduced(db, user_id, day))
    )
    fresh = content.new_words(db, is_production, repo.item_ids(db, user_id), allowed)
    return _Plan(due_total=due_total, due=due, fresh=fresh)


def preview_queue(
    db: Session, user_id: uuid.UUID, is_production: bool, day: date, until: datetime, new_per_day: int
) -> QueuePreview:
    plan = _plan(db, user_id, is_production, day, until, new_per_day)
    words = content.words(db, is_production, [card.item_id for card in plan.due])
    topics = [words[card.item_id].topic for card in plan.due] + [word.topic for word in plan.fresh]
    return QueuePreview(
        due_total=plan.due_total,
        due=len(plan.due),
        fresh=len(plan.fresh),
        topics=most_common(topics, TOPICS_SHOWN),
    )


def build_queue(
    db: Session,
    user_id: uuid.UUID,
    is_production: bool,
    day: date,
    until: datetime,
    new_per_day: int,
    now: datetime,
) -> list[uuid.UUID]:
    plan = _plan(db, user_id, is_production, day, until, new_per_day)
    fresh = repo.insert_cards(db, user_id, WORD, [word.id for word in plan.fresh], day, now)
    return [card.id for card in plan.due] + fresh


def due_count(db: Session, user_id: uuid.UUID, is_production: bool, until: datetime) -> int:
    return min(repo.count_due(db, user_id, content.word_ids(db, is_production), until), QUEUE_LIMIT)


def _state(card: SrsCard) -> scheduler.CardState:
    return scheduler.CardState(
        due_at=card.due_at,
        state=card.state,
        step=card.step,
        stability=card.stability,
        difficulty=card.difficulty,
        last_review_at=card.last_review_at,
    )


def _session_cards(
    db: Session, user_id: uuid.UUID, card_ids: Sequence[uuid.UUID], is_production: bool
) -> tuple[list[SrsCard], dict[str, content.Word]]:
    cards = {card.id: card for card in repo.get_cards(db, user_id, card_ids)}
    words = content.words(db, is_production, [card.item_id for card in cards.values()])
    visible = [cards[card_id] for card_id in card_ids if card_id in cards and cards[card_id].item_id in words]
    return visible, words


def _ratings(db: Session, user_id: uuid.UUID, session_id: uuid.UUID) -> dict[uuid.UUID, list[int]]:
    ratings: dict[uuid.UUID, list[int]] = defaultdict(list)
    for review in repo.session_reviews(db, user_id, session_id):
        ratings[review.card_id].append(review.rating)
    return ratings


def _remaining(cards: list[SrsCard], ratings: dict[uuid.UUID, list[int]]) -> list[tuple[SrsCard, bool]]:
    unseen = [(card, False) for card in cards if not ratings.get(card.id)]
    returning = [(card, True) for card in cards if ratings.get(card.id) == [AGAIN]]
    return unseen + returning


def progress(
    db: Session, user_id: uuid.UUID, session_id: uuid.UUID, card_ids: Sequence[uuid.UUID], is_production: bool
) -> Progress:
    cards, _ = _session_cards(db, user_id, card_ids, is_production)
    remaining = _remaining(cards, _ratings(db, user_id, session_id))
    return Progress(total=len(cards), done=len(cards) - len(remaining))


def _card_out(card: SrsCard, word: content.Word, returns: bool, now: datetime) -> Card:
    return Card(
        id=card.id,
        item_id=card.item_id,
        topic=word.topic,
        direction="recognise" if card.reps == 0 else "produce",
        term=word.term,
        pos=word.pos,
        meaning_vi=word.meaning_vi,
        example=word.example,
        collocations=list(word.collocations),
        register=word.register,
        source="starter",
        seen=card.reps,
        intervals=Intervals(**scheduler.preview(_state(card), now)),
        returns=returns,
    )


def warm_up(
    db: Session,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    card_ids: Sequence[uuid.UUID],
    is_production: bool,
    now: datetime,
) -> WarmUpOut:
    cards, words = _session_cards(db, user_id, card_ids, is_production)
    remaining = _remaining(cards, _ratings(db, user_id, session_id))
    return WarmUpOut(
        total=len(cards),
        done=len(cards) - len(remaining),
        cards=[_card_out(card, words[card.item_id], returns, now) for card, returns in remaining],
    )


def _same_review(review: SrsReview, session_id: uuid.UUID, body: ReviewIn) -> bool:
    return (review.session_id, review.card_id, review.rating) == (
        session_id,
        body.card_id,
        RATING_VALUES[body.rating],
    )


def _review_conflict() -> ApiError:
    return ApiError(409, ErrorCode.REVIEW_CONFLICT, "this review id was used for another rating")


def _check_in_queue(
    db: Session,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    card_ids: Sequence[uuid.UUID],
    body: ReviewIn,
    is_production: bool,
) -> None:
    cards, _ = _session_cards(db, user_id, card_ids, is_production)
    remaining = {card.id for card, _ in _remaining(cards, _ratings(db, user_id, session_id))}
    if body.card_id in remaining:
        return
    if repo.get_card(db, user_id, body.card_id) is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "card not found")
    raise ApiError(409, ErrorCode.CARD_NOT_IN_QUEUE, "this card is not waiting in the warm-up")


def review(
    db: Session,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    card_ids: Sequence[uuid.UUID],
    body: ReviewIn,
    is_production: bool,
    now: datetime,
) -> WarmUpOut:
    existing = repo.find_review(db, user_id, body.id)
    if existing is not None:
        if not _same_review(existing, session_id, body):
            raise _review_conflict()
        return warm_up(db, user_id, session_id, card_ids, is_production, now)
    _check_in_queue(db, user_id, session_id, card_ids, body, is_production)
    card = repo.lock_card(db, user_id, body.card_id)
    after = scheduler.review(_state(card), body.rating, now)
    rating = RATING_VALUES[body.rating]
    inserted = repo.insert_review(
        db,
        {
            "id": body.id,
            "user_id": user_id,
            "card_id": card.id,
            "session_id": session_id,
            "rating": rating,
            "reviewed_at": now,
            "state_before": card.state,
            "due_before": card.due_at,
            "due_after": after.due_at,
        },
    )
    if not inserted:
        raise _review_conflict()
    card.lapses += int(rating == AGAIN and card.reps > 0)
    card.reps += 1
    card.due_at, card.state, card.step = after.due_at, after.state, after.step
    card.stability, card.difficulty, card.last_review_at = (
        after.stability,
        after.difficulty,
        after.last_review_at,
    )
    db.flush()
    return warm_up(db, user_id, session_id, card_ids, is_production, now)


def strength(days: int) -> int:
    return 1 + sum(days > limit for limit in STRENGTH_LIMITS)


def _interval_days(card: SrsCard) -> int:
    return (card.due_at - (card.last_review_at or card.due_at)).days


def summary(
    db: Session, user_id: uuid.UUID, session_id: uuid.UUID, card_ids: Sequence[uuid.UUID], is_production: bool
) -> WarmUpSummary:
    cards, words = _session_cards(db, user_id, card_ids, is_production)
    ratings = _ratings(db, user_id, session_id)
    rated = [card for card in cards if ratings.get(card.id)]
    right = {card.id for card in rated if ratings[card.id][0] != AGAIN}
    by_topic: dict[str, list[SrsCard]] = defaultdict(list)
    for card in rated:
        by_topic[words[card.item_id].topic].append(card)
    topics = []
    for name in most_common([words[card.item_id].topic for card in rated]):
        group = by_topic[name]
        days = min(_interval_days(card) for card in group)
        topics.append(
            SummaryTopic(
                name=name,
                right=sum(card.id in right for card in group),
                total=len(group),
                next_review_days=days,
                strength=strength(days),
            )
        )
    misses = [
        SummaryMiss(term=word.term, meaning_vi=word.meaning_vi, example=word.example)
        for word in (words[card.item_id] for card in rated if card.id not in right)
    ]
    return WarmUpSummary(right=len(right), total=len(rated), topics=topics, misses=misses)


def export_cards(db: Session, user_id: uuid.UUID) -> list[SrsCard]:
    return repo.list_cards(db, user_id)


def export_reviews(db: Session, user_id: uuid.UUID) -> list[SrsReview]:
    return repo.list_reviews(db, user_id)
