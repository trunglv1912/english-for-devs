import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from app.core.schemas import Input
from app.modules.phrases.schemas import WarmUpSummary

StepKind = Literal["warm_up"]
StepStatus = Literal["pending", "done"]
SessionStatus = Literal["active", "finished", "expired", "discarded"]


class StoredStep(BaseModel):
    kind: StepKind
    status: StepStatus
    minutes: int
    card_ids: list[uuid.UUID]


class Habit(BaseModel):
    streak_days: int
    week_done: int
    strip: list[bool]


class PlanStep(BaseModel):
    kind: StepKind
    minutes: int
    count: int
    due: int
    fresh: int
    topics: list[str]


class Plan(BaseModel):
    minutes: int
    steps: list[PlanStep]


class CatchUp(BaseModel):
    due_total: int
    tonight: int
    days: int


class SessionStep(BaseModel):
    position: int
    kind: StepKind
    status: StepStatus
    minutes: int
    total: int
    done: int


class Summary(WarmUpSummary):
    minutes_spent: int | None
    tomorrow_due: int


class SessionOut(BaseModel):
    id: uuid.UUID
    study_day: date
    minutes: int
    status: SessionStatus
    started_at: datetime
    finished_at: datetime | None
    current: int | None
    minutes_left: int
    steps: list[SessionStep]
    summary: Summary | None


class TodayOut(BaseModel):
    study_day: date
    habit: Habit
    plan: Plan
    catch_up: CatchUp | None
    active: SessionOut | None
    finished: SessionOut | None


class StartIn(Input):
    restart: bool = False
