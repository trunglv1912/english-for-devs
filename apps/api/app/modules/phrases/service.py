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
class _Queue:
    due_total: int
    due: list[SrsCard]
    carried: list[SrsCard]
    fresh: list[content.Word]
    words: dict[str, content.Word]

    @property
    def topics(self) -> list[str]:
        known = [self.words[card.item_id].topic for card in (*self.due, *self.carried)]
        return most_common(known + [word.topic for word in self.fresh], TOPICS_SHOWN)


def most_common(names: Sequence[str], limit: int | None = None) -> list[str]:
    counts = Counter(names)
    return sorted(counts, key=lambda name: (-counts[name], names.index(name)))[:limit]


def _queue(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, day: date, until: datetime, new_per_day: int
) -> _Queue:
    visible = content.word_ids(db, catalog)
    due_total = repo.count_due(db, user_id, visible, until)
    due = repo.cards_due(db, user_id, visible, until, QUEUE_LIMIT)
    room = max(QUEUE_LIMIT - due_total, 0)
    unrated = {card.item_id: card for card in repo.unrated_cards(db, user_id, visible)} if room else {}
    words = content.words(db, catalog, [card.item_id for card in due] + list(unrated))
    carried = [unrated[item_id] for item_id in words if item_id in unrated][:room]
    allowed = room - len(carried)
    if allowed > 0:
        allowed = min(allowed, new_per_day - repo.count_introduced_since(db, user_id, day))
    fresh = content.new_words(db, catalog, repo.item_ids(db, user_id), allowed) if allowed > 0 else []
    return _Queue(due_total=due_total, due=due, carried=carried, fresh=fresh, words=words)


def preview_queue(
    db: Session, catalog: content.Catalog, user_id: uuid.UUID, day: date, until: datetime, new_per_day: int
) -> QueuePreview:
    queue = _queue(db, catalog, user_id, day, until, new_per_day)
    return QueuePreview(
        due_total=queue.due_total,
        due=len(queue.due),
        fresh=len(queue.carried) + len(queue.fresh),
        topics=queue.topics,
    )


def build_queue(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    day: date,
    until: datetime,
    new_per_day: int,
    now: datetime,
) -> list[uuid.UUID]:
    queue = _queue(db, catalog, user_id, day, until, new_per_day)
    fresh = repo.insert_cards(db, user_id, WORD, [word.id for word in queue.fresh], day, now)
    return [card.id for card in (*queue.due, *queue.carried)] + fresh


def due_count(db: Session, catalog: content.Catalog, user_id: uuid.UUID, until: datetime) -> int:
    return min(repo.count_due(db, user_id, content.word_ids(db, catalog), until), QUEUE_LIMIT)


@dataclass(frozen=True)
class WarmUp:
    session_id: uuid.UUID
    cards: list[SrsCard]
    words: dict[str, content.Word]
    ratings: dict[uuid.UUID, list[int]]

    def remaining(self) -> list[tuple[SrsCard, bool]]:
        unseen = [(card, False) for card in self.cards if not self.ratings.get(card.id)]
        returning = [(card, True) for card in self.cards if self.ratings.get(card.id) == [AGAIN]]
        return unseen + returning

    def progress(self) -> Progress:
        return Progress(total=len(self.cards), done=len(self.cards) - len(self.remaining()))


def load_warm_up(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    card_ids: Sequence[uuid.UUID],
) -> WarmUp:
    cards = {card.id: card for card in repo.get_cards(db, user_id, card_ids)}
    words = content.words(db, catalog, [card.item_id for card in cards.values()])
    ratings: dict[uuid.UUID, list[int]] = defaultdict(list)
    for review in repo.session_reviews(db, user_id, session_id):
        ratings[review.card_id].append(review.rating)
    visible = [cards[card_id] for card_id in card_ids if card_id in cards and cards[card_id].item_id in words]
    return WarmUp(session_id=session_id, cards=visible, words=words, ratings=ratings)


def _state(card: SrsCard) -> scheduler.CardState:
    return scheduler.CardState(
        due_at=card.due_at,
        state=card.state,
        step=card.step,
        stability=card.stability,
        difficulty=card.difficulty,
        last_review_at=card.last_review_at,
    )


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


def warm_up_out(warm_up: WarmUp, now: datetime) -> WarmUpOut:
    progress = warm_up.progress()
    return WarmUpOut(
        total=progress.total,
        done=progress.done,
        cards=[
            _card_out(card, warm_up.words[card.item_id], returns, now)
            for card, returns in warm_up.remaining()
        ],
    )


def _same_review(review: SrsReview, session_id: uuid.UUID, body: ReviewIn) -> bool:
    expected = (session_id, body.card_id, RATING_VALUES[body.rating])
    return (review.session_id, review.card_id, review.rating) == expected


def _review_conflict() -> ApiError:
    return ApiError(409, ErrorCode.REVIEW_CONFLICT, "this review id was used for another rating")


def _check_in_queue(db: Session, user_id: uuid.UUID, warm_up: WarmUp, card_id: uuid.UUID) -> None:
    if card_id in {card.id for card, _ in warm_up.remaining()}:
        return
    if repo.get_card(db, user_id, card_id) is None:
        raise ApiError(404, ErrorCode.NOT_FOUND, "card not found")
    raise ApiError(409, ErrorCode.CARD_NOT_IN_QUEUE, "this card is not waiting in the warm-up")


def review(db: Session, user_id: uuid.UUID, warm_up: WarmUp, body: ReviewIn, now: datetime) -> WarmUpOut:
    existing = repo.find_review(db, user_id, body.id)
    if existing is not None:
        if not _same_review(existing, warm_up.session_id, body):
            raise _review_conflict()
        return warm_up_out(warm_up, now)
    _check_in_queue(db, user_id, warm_up, body.card_id)
    card = repo.lock_card(db, user_id, body.card_id)
    after = scheduler.review(_state(card), body.rating, now)
    rating = RATING_VALUES[body.rating]
    inserted = repo.insert_review(
        db,
        {
            "id": body.id,
            "user_id": user_id,
            "card_id": card.id,
            "session_id": warm_up.session_id,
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
    warm_up.ratings[card.id].append(rating)
    return warm_up_out(warm_up, now)


def strength(days: int) -> int:
    return 1 + sum(days > limit for limit in STRENGTH_LIMITS)


def _interval_days(card: SrsCard) -> int:
    return (card.due_at - (card.last_review_at or card.due_at)).days


def summary(warm_up: WarmUp) -> WarmUpSummary:
    ratings, words = warm_up.ratings, warm_up.words
    rated = [card for card in warm_up.cards if ratings.get(card.id)]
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
