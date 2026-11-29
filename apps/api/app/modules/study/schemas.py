import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.core.schemas import Input
from app.modules.phrases.schemas import WarmUpSummary
from app.modules.tenses.schemas import StepKey, StepNumber, UnitRef

StepStatus = Literal["pending", "done"]
SessionStatus = Literal["active", "finished", "expired", "discarded"]


class StoredWarmUp(BaseModel):
    kind: Literal["warm_up"]
    status: StepStatus
    minutes: int
    card_ids: list[uuid.UUID]


class StoredTense(BaseModel):
    kind: Literal["tense"]
    status: StepStatus
    minutes: int
    unit_id: str
    unit_step: StepNumber


StoredStep = Annotated[StoredWarmUp | StoredTense, Field(discriminator="kind")]


class Habit(BaseModel):
    streak_days: int
    week_done: int
    strip: list[bool]


class WarmUpPlanStep(BaseModel):
    kind: Literal["warm_up"]
    minutes: int
    count: int
    due: int
    fresh: int
    topics: list[str]


class TensePlanStep(BaseModel):
    kind: Literal["tense"]
    minutes: int
    unit_id: str
    title: str
    level: str
    number: int
    unit_step: StepNumber
    step_key: StepKey


PlanStep = Annotated[WarmUpPlanStep | TensePlanStep, Field(discriminator="kind")]


class Plan(BaseModel):
    minutes: int
    steps: list[PlanStep]


class CatchUp(BaseModel):
    due_total: int
    tonight: int
    days: int


class WarmUpStudyStep(BaseModel):
    position: int
    kind: Literal["warm_up"]
    status: StepStatus
    minutes: int
    total: int
    done: int


class TenseStudyStep(BaseModel):
    position: int
    kind: Literal["tense"]
    status: StepStatus
    minutes: int
    total: int
    done: int
    unit_id: str
    title: str
    unit_step: StepNumber
    step_key: StepKey


StudyStep = Annotated[WarmUpStudyStep | TenseStudyStep, Field(discriminator="kind")]


class TensePracticeResult(BaseModel):
    right: int
    total: int
    passed: bool


class TenseSummary(BaseModel):
    unit_id: str
    title: str
    unit_step: StepNumber
    step_key: StepKey
    practice: TensePracticeResult | None
    unit_done: bool
    opened: UnitRef | None


class Summary(WarmUpSummary):
    minutes_spent: int | None
    tomorrow_due: int
    tense: TenseSummary | None


class SessionOut(BaseModel):
    id: uuid.UUID
    study_day: date
    minutes: int
    status: SessionStatus
    started_at: datetime
    finished_at: datetime | None
    current: int | None
    minutes_left: int
    steps: list[StudyStep]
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
