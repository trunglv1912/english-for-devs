import uuid
from datetime import datetime
from typing import Annotated, Literal, Self
from zoneinfo import available_timezones

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from app.core.security import normalize_email
from app.modules.meta import service as meta

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
NormalizedEmail = Annotated[EmailStr, AfterValidator(normalize_email)]


def _known_timezone(value: str) -> str:
    if value not in available_timezones():
        raise ValueError("unknown timezone")
    return value


Timezone = Annotated[str, AfterValidator(_known_timezone)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    explanation_lang: str
    industry: str
    role: str
    role_other: str | None
    goal: str
    session_minutes: int
    reminder_time: str | None
    new_phrases_per_day: int
    appearance: str
    keep_original: bool
    timezone: str


class SettingsUpdate(Input):
    explanation_lang: meta.ExplanationLang | None = None
    industry: meta.Industry | None = None
    role: meta.Role | None = None
    role_other: ShortText | None = None
    goal: meta.Goal | None = None
    session_minutes: meta.SessionMinutes | None = None
    reminder_time: meta.ReminderTime = None
    new_phrases_per_day: meta.NewPhrasesPerDay | None = None
    appearance: meta.Appearance | None = None
    keep_original: bool | None = None
    timezone: Timezone | None = None

    @model_validator(mode="after")
    def no_null_for_required(self) -> Self:
        nullable = {"role_other", "reminder_time"}
        nulls = sorted(name for name in self.model_fields_set - nullable if getattr(self, name) is None)
        if nulls:
            raise ValueError(f"cannot be null: {', '.join(nulls)}")
        return self


class OnboardingOut(BaseModel):
    step: int
    done: bool


class DeletionOut(BaseModel):
    requested_at: datetime
    due_at: datetime


class MeOut(BaseModel):
    id: uuid.UUID
    email: str
    onboarding: OnboardingOut
    settings: SettingsOut
    deletion: DeletionOut | None


class AboutYouData(Input):
    explanation_lang: meta.ExplanationLang
    role: meta.Role
    role_other: ShortText | None = None


class GoalData(Input):
    goal: meta.Goal


class SessionData(Input):
    session_minutes: meta.SessionMinutes
    reminder_time: meta.ReminderTime


class StepInput[DataT: BaseModel](Input):
    skip: bool = False
    data: DataT | None = None

    @model_validator(mode="after")
    def data_or_skip(self) -> Self:
        if self.skip == (self.data is not None):
            raise ValueError("send either data or skip: true")
        return self


class AboutYouStep(StepInput[AboutYouData]):
    step: Literal[1]


class GoalStep(StepInput[GoalData]):
    step: Literal[2]


class SessionStep(StepInput[SessionData]):
    step: Literal[3]


OnboardingUpdate = Annotated[AboutYouStep | GoalStep | SessionStep, Field(discriminator="step")]


class TeacherIn(Input):
    name: ShortText
    email: NormalizedEmail


class TeacherUpdate(Input):
    name: ShortText | None = None
    email: NormalizedEmail | None = None


class TeacherOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    created_at: datetime


class ExportedUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    created_at: datetime
    consent_at: datetime
    consent_version: str
    onboarding_step: int
    onboarded_at: datetime | None
    deletion_requested_at: datetime | None
    deletion_due_at: datetime | None


class ExportedSession(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    last_seen_at: datetime
    expires_at: datetime
    user_agent: str | None


class ExportOut(BaseModel):
    exported_at: datetime
    user: ExportedUser
    settings: SettingsOut
    teachers: list[TeacherOut]
    sessions: list[ExportedSession]
