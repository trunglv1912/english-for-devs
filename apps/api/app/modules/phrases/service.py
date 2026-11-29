import uuid
from collections import Counter, defaultdict
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.core.errors import ApiError, ErrorCode
from app.core.studyday import ONE_DAY
from app.modules.content import service as content
from app.modules.phrases import repo, scheduler
from app.modules.phrases.models import SrsCard, SrsReview
from app.modules.phrases.schemas import (
    Card,
    Intervals,
    LibraryOut,
    LibraryTopic,
    LibraryWord,
    PausedCard,
    ReviewIn,
    ReviewQueueOut,
    SummaryMiss,
    SummaryTopic,
    WarmUpOut,
    WarmUpSummary,
    WordState,
)

QUEUE_LIMIT = 40
REVIEW_BATCH = 10
LIBRARY_MAX = 300
LEECH_LAPSES = 6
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
        unseen = [
            (card, False)
            for card in self.cards
            if card.suspended_at is None and not self.ratings.get(card.id)
        ]
        returning = [
            (card, True)
            for card in self.cards
            if self.ratings.get(card.id) == [AGAIN] and not is_leech(card.lapses)
        ]
        return unseen + returning

    def progress(self) -> Progress:
        return Progress(total=len(self.cards), done=len(self.cards) - len(self.remaining()))


def load_warm_up(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    card_ids: Sequence[uuid.UUID],
    since: datetime,
) -> WarmUp:
    cards = {card.id: card for card in repo.get_cards(db, user_id, card_ids)}
    words = content.words(db, catalog, [card.item_id for card in cards.values()])
    ratings: dict[uuid.UUID, list[int]] = defaultdict(list)
    for review in repo.session_reviews(db, user_id, session_id, card_ids, since):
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


def _paused(card: SrsCard | None, word: content.Word | None, reviewed_at: datetime) -> PausedCard | None:
    if card is None or word is None or card.suspended_at != reviewed_at:
        return None
    return PausedCard(card_id=card.id, term=word.term, lapses=card.lapses)


def warm_up_out(warm_up: WarmUp, now: datetime, paused: PausedCard | None = None) -> WarmUpOut:
    progress = warm_up.progress()
    return WarmUpOut(
        total=progress.total,
        done=progress.done,
        cards=[
            _card_out(card, warm_up.words[card.item_id], returns, now)
            for card, returns in warm_up.remaining()
        ],
        paused=paused,
    )


def _same_review(review: SrsReview, session_id: uuid.UUID | None, body: ReviewIn) -> bool:
    expected = (session_id, body.card_id, RATING_VALUES[body.rating])
    return (review.session_id, review.card_id, review.rating) == expected


def _review_conflict() -> ApiError:
    return ApiError(409, ErrorCode.REVIEW_CONFLICT, "this review id was used for another rating")


def _card_not_found() -> ApiError:
    return ApiError(404, ErrorCode.NOT_FOUND, "card not found")


def _not_in_queue() -> ApiError:
    return ApiError(409, ErrorCode.CARD_NOT_IN_QUEUE, "this card is not waiting in the warm-up")


def _check_in_queue(db: Session, user_id: uuid.UUID, warm_up: WarmUp, card_id: uuid.UUID) -> None:
    if card_id in {card.id for card, _ in warm_up.remaining()}:
        return
    if repo.get_card(db, user_id, card_id) is None:
        raise _card_not_found()
    raise _not_in_queue()


def _locked(db: Session, user_id: uuid.UUID, card_id: uuid.UUID) -> SrsCard:
    card = repo.lock_card(db, user_id, card_id)
    if card is None:
        raise _card_not_found()
    return card


def is_leech(lapses: int) -> bool:
    return lapses > 0 and lapses % LEECH_LAPSES == 0


def leech_step(lapses: int, reps: int, rating: int) -> tuple[int, bool]:
    lapse = rating == AGAIN and reps > 0
    lapses += lapse
    return lapses, lapse and is_leech(lapses)


def apply_rating(card: SrsCard, rating: scheduler.RatingName, now: datetime) -> scheduler.CardState:
    after = scheduler.review(_state(card), rating, now)
    card.lapses, pause = leech_step(card.lapses, card.reps, RATING_VALUES[rating])
    card.reps += 1
    card.due_at, card.state, card.step = after.due_at, after.state, after.step
    card.stability, card.difficulty, card.last_review_at = (
        after.stability,
        after.difficulty,
        after.last_review_at,
    )
    if pause:
        card.suspended_at = now
    return after


def unpause(card: SrsCard, now: datetime) -> None:
    if card.suspended_at is not None:
        card.suspended_at, card.due_at = None, now


def _rate(
    db: Session,
    user_id: uuid.UUID,
    card: SrsCard,
    body: ReviewIn,
    session_id: uuid.UUID | None,
    now: datetime,
) -> None:
    state_before, due_before = card.state, card.due_at
    after = apply_rating(card, body.rating, now)
    inserted = repo.insert_review(
        db,
        {
            "id": body.id,
            "user_id": user_id,
            "card_id": card.id,
            "session_id": session_id,
            "rating": RATING_VALUES[body.rating],
            "reviewed_at": now,
            "state_before": state_before,
            "due_before": due_before,
            "due_after": after.due_at,
        },
    )
    if not inserted:
        raise _review_conflict()
    db.flush()


def review(db: Session, user_id: uuid.UUID, warm_up: WarmUp, body: ReviewIn, now: datetime) -> WarmUpOut:
    existing = repo.find_review(db, user_id, body.id)
    if existing is not None:
        if not _same_review(existing, warm_up.session_id, body):
            raise _review_conflict()
        card = next((card for card in warm_up.cards if card.id == body.card_id), None)
        word = warm_up.words.get(card.item_id) if card else None
        return warm_up_out(warm_up, now, _paused(card, word, existing.reviewed_at))
    _check_in_queue(db, user_id, warm_up, body.card_id)
    reps_seen = next(card.reps for card in warm_up.cards if card.id == body.card_id)
    card = _locked(db, user_id, body.card_id)
    if card.suspended_at is not None or card.reps != reps_seen:
        raise _not_in_queue()
    _rate(db, user_id, card, body, warm_up.session_id, now)
    warm_up.ratings[card.id].append(RATING_VALUES[body.rating])
    return warm_up_out(warm_up, now, _paused(card, warm_up.words[card.item_id], now))


def strength(days: int) -> int:
    return 1 + sum(days > limit for limit in STRENGTH_LIMITS)


def _interval_days(card: SrsCard) -> int:
    return scheduler.interval_days(card.stability) if card.stability is not None else 0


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


def is_due(card: SrsCard, until: datetime) -> bool:
    return card.reps > 0 and card.suspended_at is None and card.due_at < until


def word_state(card: SrsCard | None, until: datetime) -> WordState:
    if card is None:
        return "new"
    if card.suspended_at is not None:
        return "paused"
    return "due" if is_due(card, until) else "learning"


def days_until(due_at: datetime, until: datetime) -> int:
    return max((due_at - until) // ONE_DAY + 1, 0)


def _library_word(word: content.Word, card: SrsCard | None, until: datetime) -> LibraryWord:
    state = word_state(card, until)
    rated = card is not None and card.reps > 0
    return LibraryWord(
        item_id=word.id,
        topic=word.topic,
        level=word.level,
        term=word.term,
        pos=word.pos,
        meaning_vi=word.meaning_vi,
        example=word.example,
        collocations=list(word.collocations),
        register=word.register,
        source="starter",
        state=state,
        card_id=card.id if card else None,
        strength=strength(_interval_days(card)) if card and rated else None,
        next_review_days=days_until(card.due_at, until) if card and rated and state != "paused" else None,
        seen=card.reps if card else 0,
        lapses=card.lapses if card else 0,
    )


def library(db: Session, catalog: content.Catalog, user_id: uuid.UUID, until: datetime) -> LibraryOut:
    found = content.all_words(db, catalog, LIBRARY_MAX + 1)
    cards = {card.item_id: card for card in repo.list_cards(db, user_id)}
    words = [_library_word(word, cards.get(word.id), until) for word in found[:LIBRARY_MAX]]
    by_topic: dict[str, list[LibraryWord]] = defaultdict(list)
    for word in words:
        by_topic[word.topic].append(word)
    states = Counter(word.state for word in words)
    return LibraryOut(
        total=len(words),
        started=len(words) - states["new"],
        due=states["due"],
        paused=states["paused"],
        topics=[
            LibraryTopic(name=name, words=len(group), due=sum(word.state == "due" for word in group))
            for name, group in by_topic.items()
        ],
        words=words,
        more=len(found) > LIBRARY_MAX,
    )


def _review_queue(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    visible: Collection[str],
    topic: str | None,
    until: datetime,
    now: datetime,
    rated: tuple[SrsCard, datetime] | None = None,
) -> ReviewQueueOut:
    due = repo.cards_due(db, user_id, visible, until, None)
    extra = [rated[0].item_id] if rated else []
    words = content.words(db, catalog, [card.item_id for card in due] + extra)
    chosen = [card for card in due if topic is None or words[card.item_id].topic == topic]
    due_items = {card.item_id for card in due}
    suggestion = None
    if topic is not None and due and not chosen:
        suggestion = most_common([word.topic for word in words.values() if word.id in due_items], 1)[0]
    next_due = None if due else repo.next_due(db, user_id, visible)
    return ReviewQueueOut(
        topic=topic,
        due=len(chosen),
        due_total=len(due),
        cards=[_card_out(card, words[card.item_id], False, now) for card in chosen[:REVIEW_BATCH]],
        suggestion=suggestion,
        next_due_days=days_until(next_due, until) if next_due else None,
        paused=_paused(rated[0], words.get(rated[0].item_id), rated[1]) if rated else None,
    )


def review_queue(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    topic: str | None,
    until: datetime,
    now: datetime,
) -> ReviewQueueOut:
    return _review_queue(db, catalog, user_id, content.word_ids(db, catalog), topic, until, now)


def rate(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    body: ReviewIn,
    topic: str | None,
    until: datetime,
    now: datetime,
) -> ReviewQueueOut:
    visible = set(content.word_ids(db, catalog))
    card = _locked(db, user_id, body.card_id)
    existing = repo.find_review(db, user_id, body.id)
    if existing is not None:
        if not _same_review(existing, None, body):
            raise _review_conflict()
        return _review_queue(db, catalog, user_id, visible, topic, until, now, (card, existing.reviewed_at))
    if not (is_due(card, until) and card.item_id in visible):
        raise ApiError(409, ErrorCode.CARD_NOT_DUE, "this card is not due for review")
    _rate(db, user_id, card, body, None, now)
    queue = _review_queue(db, catalog, user_id, visible, topic, until, now, (card, now))
    db.commit()
    return queue


def resume(
    db: Session,
    catalog: content.Catalog,
    user_id: uuid.UUID,
    card_id: uuid.UUID,
    until: datetime,
    now: datetime,
) -> LibraryWord:
    card = _locked(db, user_id, card_id)
    word = content.words(db, catalog, [card.item_id]).get(card.item_id)
    if word is None:
        raise _card_not_found()
    unpause(card, now)
    out = _library_word(word, card, until)
    db.commit()
    return out


def export_cards(db: Session, user_id: uuid.UUID) -> list[SrsCard]:
    return repo.list_cards(db, user_id)


def export_reviews(db: Session, user_id: uuid.UUID) -> list[SrsReview]:
    return repo.list_reviews(db, user_id)
