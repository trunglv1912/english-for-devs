from enum import IntEnum
from typing import Literal

from pydantic import BaseModel

from app.modules.practice.schemas import RunOut

UnitState = Literal["done", "current", "open", "locked"]
StepNumber = Literal[1, 2, 3, 4]
StepKey = Literal["concept", "examples", "practice", "use"]


class AckStep(IntEnum):
    CONCEPT = 1
    EXAMPLES = 2
    USE = 4


class PathUnit(BaseModel):
    id: str
    level: str
    number: int
    title: str
    state: UnitState
    step: StepNumber | None


class PathOut(BaseModel):
    done: int
    total: int
    current: str | None
    units: list[PathUnit]


class UnitStepOut(BaseModel):
    n: StepNumber
    key: StepKey
    done: bool


class LessonMistake(BaseModel):
    wrong: str
    right: str
    why_vi: str


class LessonPair(BaseModel):
    teammate: str
    client: str


class Lesson(BaseModel):
    rule_en: str
    rule_vi: str
    form: list[str]
    examples: list[str]
    mistakes: list[LessonMistake]
    pairs: list[LessonPair]


class BestScore(BaseModel):
    right: int
    total: int


class UnitPractice(BaseModel):
    count: int
    passed: bool
    fails: int
    best: BestScore | None
    run: RunOut | None


class UnitUse(BaseModel):
    prompt: str
    seen: bool


class UnitRef(BaseModel):
    id: str
    title: str


class Unlock(BaseModel):
    practice_ok: bool
    real_use_ok: Literal[False]
    next: UnitRef | None


class TenseUnitOut(BaseModel):
    id: str
    level: str
    number: int
    title: str
    goal: str
    state: UnitState
    step: StepNumber | None
    steps: list[UnitStepOut]
    lesson: Lesson
    practice: UnitPractice
    use: UnitUse
    unlock: Unlock
