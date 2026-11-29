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


class WarmUpOut(BaseModel):
    total: int
    done: int
    cards: list[Card]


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
