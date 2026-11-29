import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.core.schemas import Input
from app.modules.phrases.scheduler import RatingName


class Intervals(BaseModel):
    again: int
    hard: int
    good: int
    easy: int


class Card(BaseModel):
    id: uuid.UUID
    item_id: str
    topic: str
    direction: Literal["recognise", "produce"]
    term: str
    pos: str
    meaning_vi: str
    example: str
    collocations: list[str]
    register_: str = Field(alias="register")
    source: Literal["starter"]
    seen: int
    intervals: Intervals
    returns: bool


class PausedCard(BaseModel):
    card_id: uuid.UUID
    term: str
    lapses: int


class WarmUpOut(BaseModel):
    total: int
    done: int
    cards: list[Card]
    paused: PausedCard | None = None


WordState = Literal["new", "learning", "due", "paused"]


class LibraryWord(BaseModel):
    item_id: str
    topic: str
    level: str
    term: str
    pos: str
    meaning_vi: str
    example: str
    collocations: list[str]
    register_: str = Field(alias="register")
    source: Literal["starter"]
    state: WordState
    card_id: uuid.UUID | None
    strength: int | None
    next_review_days: int | None
    seen: int
    lapses: int


class LibraryTopic(BaseModel):
    name: str
    words: int
    due: int


class LibraryOut(BaseModel):
    total: int
    started: int
    due: int
    paused: int
    topics: list[LibraryTopic]
    words: list[LibraryWord]
    more: bool


class ReviewQueueOut(BaseModel):
    topic: str | None
    due: int
    due_total: int
    cards: list[Card]
    suggestion: str | None
    next_due_days: int | None
    paused: PausedCard | None


class ReviewIn(Input):
    id: uuid.UUID
    card_id: uuid.UUID
    rating: RatingName


class SummaryTopic(BaseModel):
    name: str
    right: int
    total: int
    next_review_days: int
    strength: int


class SummaryMiss(BaseModel):
    term: str
    meaning_vi: str
    example: str


class WarmUpSummary(BaseModel):
    right: int
    total: int
    topics: list[SummaryTopic]
    misses: list[SummaryMiss]
