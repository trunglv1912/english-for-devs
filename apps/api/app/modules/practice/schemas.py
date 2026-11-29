import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from app.core.schemas import Input

RunKind = Literal["unit", "set"]
RunStatus = Literal["active", "passed", "failed", "done"]
PracticeSetKind = Literal["missed", "level"]
PracticeSkill = Literal["tense", "pattern"]
OutcomeName = Literal["right", "also", "wrong", "check"]
ItemType = Literal["choose", "fill", "rewrite"]
Audience = Literal["teammate", "manager", "client"]
AnswerText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300, pattern=r"^[^\x00]*$")
]
ItemId = Annotated[str, StringConstraints(min_length=1, max_length=80)]


class PracticeItem(BaseModel):
    id: str
    type: ItemType
    prompt: str
    source: str | None
    options: list[str]
    audience: Audience | None


class PracticeAnswer(BaseModel):
    id: uuid.UUID
    item_id: str
    outcome: OutcomeName
    yours: str
    sentence: str
    why_vi: str
    rule_en: str | None


class ReturnedProgress(BaseModel):
    position: int
    total: int


class RunOut(BaseModel):
    id: uuid.UUID
    kind: RunKind
    ref: str
    status: RunStatus
    total: int
    done: int
    right: int
    position: int
    item: PracticeItem | None
    pending: PracticeAnswer | None
    returned: ReturnedProgress | None = None


class AnswerIn(Input):
    id: uuid.UUID
    item_id: ItemId
    answer: AnswerText
    attempt_no: Literal[1, 2] | None = None


class AnswerOut(BaseModel):
    answer: PracticeAnswer
    run: RunOut


class SelfCheckIn(Input):
    right: bool


class ActiveSetRun(BaseModel):
    id: uuid.UUID
    position: int
    total: int


class PracticeSetOut(BaseModel):
    id: str
    kind: PracticeSetKind
    level: str | None
    skills: list[PracticeSkill]
    questions: int
    minutes: int
    run: ActiveSetRun | None


class PracticeSetsOut(BaseModel):
    missed: PracticeSetOut
    sets: list[PracticeSetOut]
