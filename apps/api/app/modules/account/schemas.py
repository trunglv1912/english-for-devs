import re
import uuid
from datetime import date, datetime
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    model_validator,
)

from app.core.schemas import Input, NormalizedEmail
from app.modules.meta import service as meta

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


TIMEZONE_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_+-]*(/[A-Za-z0-9_+-]+)*")
HOST_ZONE_FILES = frozenset({"localtime", "posixrules"})
# WHY: browsers still report pre-2020 IANA names, and slim tzdata builds ship without the legacy links.
TIMEZONE_ALIASES = {
    "America/Buenos_Aires": "America/Argentina/Buenos_Aires",
    "America/Catamarca": "America/Argentina/Catamarca",
    "America/Cordoba": "America/Argentina/Cordoba",
    "America/Godthab": "America/Nuuk",
    "America/Indianapolis": "America/Indiana/Indianapolis",
    "America/Jujuy": "America/Argentina/Jujuy",
    "America/Louisville": "America/Kentucky/Louisville",
    "America/Mendoza": "America/Argentina/Mendoza",
    "Asia/Ashkhabad": "Asia/Ashgabat",
    "Asia/Calcutta": "Asia/Kolkata",
    "Asia/Chongqing": "Asia/Shanghai",
    "Asia/Dacca": "Asia/Dhaka",
    "Asia/Istanbul": "Europe/Istanbul",
    "Asia/Katmandu": "Asia/Kathmandu",
    "Asia/Macao": "Asia/Macau",
    "Asia/Rangoon": "Asia/Yangon",
    "Asia/Saigon": "Asia/Ho_Chi_Minh",
    "Asia/Thimbu": "Asia/Thimphu",
    "Asia/Ujung_Pandang": "Asia/Makassar",
    "Asia/Ulan_Bator": "Asia/Ulaanbaatar",
    "Atlantic/Faeroe": "Atlantic/Faroe",
    "Europe/Kiev": "Europe/Kyiv",
    "Pacific/Enderbury": "Pacific/Kanton",
    "Pacific/Ponape": "Pacific/Pohnpei",
    "Pacific/Truk": "Pacific/Chuuk",
}


def _known_timezone(value: str) -> str:
    name = TIMEZONE_ALIASES.get(value, value)
    if name in HOST_ZONE_FILES or not TIMEZONE_NAME.fullmatch(name):
        raise ValueError("unknown timezone")
    try:
        ZoneInfo(name)
    except (KeyError, ValueError, OSError) as error:
        raise ValueError("unknown timezone") from error
    return name


Timezone = Annotated[str, StringConstraints(max_length=64), AfterValidator(_known_timezone)]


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


class ExportedStudySession(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    study_day: date
    kind: str
    minutes: int
    status: str
    steps: list[dict[str, JsonValue]]
    started_at: datetime
    finished_at: datetime | None


class ExportedCard(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    item_kind: str
    item_id: str
    introduced_on: date
    due_at: datetime
    state: int
    step: int | None
    stability: float | None
    difficulty: float | None
    last_review_at: datetime | None
    reps: int
    lapses: int
    suspended_at: datetime | None


class ExportedReview(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    card_id: uuid.UUID
    session_id: uuid.UUID | None
    rating: int
    reviewed_at: datetime
    state_before: int
    due_before: datetime
    due_after: datetime


class ExportedUnitProgress(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    unit_id: str
    concept_at: datetime | None
    examples_at: datetime | None
    use_seen_at: datetime | None
    updated_at: datetime


class ExportedPracticeRun(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    kind: str
    ref: str
    item_ids: list[str]
    status: str
    right_count: int
    started_at: datetime
    finished_at: datetime | None


class ExportedPracticeAttempt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    run_id: uuid.UUID
    item_id: str
    item_version: int
    attempt_no: int
    answer: str
    outcome: str
    graded_by: str
    answered_at: datetime


class ExportedStudyReminder(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    study_day: date
    sent_at: datetime


class ExportOut(BaseModel):
    exported_at: datetime
    user: ExportedUser
    settings: SettingsOut
    teachers: list[TeacherOut]
    sessions: list[ExportedSession]
    study_sessions: list[ExportedStudySession]
    srs_cards: list[ExportedCard]
    srs_reviews: list[ExportedReview]
    unit_progress: list[ExportedUnitProgress]
    practice_runs: list[ExportedPracticeRun]
    practice_attempts: list[ExportedPracticeAttempt]
    study_reminders: list[ExportedStudyReminder] = Field(default_factory=list)


LinkToken = Annotated[str, StringConstraints(min_length=1, max_length=200)]


class ReminderLinkIn(Input):
    token: LinkToken


class ReminderChangeIn(Input):
    token: LinkToken
    reminder_time: meta.ReminderTime


class ReminderLinkOut(BaseModel):
    reminder_time: str | None
    options: list[str]
