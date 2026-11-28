from collections.abc import Callable
from typing import Annotated

from pydantic import AfterValidator

from app.modules.meta.schemas import Defaults, KeyedOption, LanguageOption, OptionsOut

LANGUAGES = (
    LanguageOption(id="vi", label="Tiếng Việt", lang="vi"),
    LanguageOption(id="en", label="English only", lang="en"),
)
INDUSTRIES = ("software",)
ROLES = ("software_engineer", "qa_engineer", "tech_lead", "pm_ba", "other")
GOALS = ("clients", "team_messages", "meetings", "career")
APPEARANCES = ("system", "light", "dark")
SESSION_MINUTES = (10, 20)
REMINDER_TIMES = ("20:30", "21:00", "21:30", None)
NEW_PHRASES_PER_DAY = (5, 10, 20)

LANGUAGE_IDS = tuple(language.id for language in LANGUAGES)
SETTING_OPTIONS: dict[str, tuple[object, ...]] = {
    "explanation_lang": LANGUAGE_IDS,
    "industry": INDUSTRIES,
    "role": ROLES,
    "goal": GOALS,
    "session_minutes": SESSION_MINUTES,
    "reminder_time": REMINDER_TIMES,
    "new_phrases_per_day": NEW_PHRASES_PER_DAY,
    "appearance": APPEARANCES,
}

DEFAULTS = Defaults(
    explanation_lang="vi",
    industry="software",
    role="software_engineer",
    goal="clients",
    session_minutes=10,
    reminder_time="21:00",
    new_phrases_per_day=10,
    appearance="system",
    keep_original=False,
    timezone="Asia/Ho_Chi_Minh",
)


def _camel(option_id: str) -> str:
    head, *rest = option_id.split("_")
    return head + "".join(part.title() for part in rest)


def _keyed(prefix: str, ids: tuple[str, ...], with_hint: bool) -> list[KeyedOption]:
    return [
        KeyedOption(
            id=option_id,
            label_key=f"{prefix}.{_camel(option_id)}",
            hint_key=f"{prefix}.{_camel(option_id)}.hint" if with_hint else None,
        )
        for option_id in ids
    ]


def options() -> OptionsOut:
    return OptionsOut(
        explanation_languages=list(LANGUAGES),
        industries=_keyed("settings.industry", INDUSTRIES, with_hint=False),
        roles=_keyed("onboarding.role", ROLES, with_hint=True),
        goals=_keyed("onboarding.goal", GOALS, with_hint=True),
        session_minutes=list(SESSION_MINUTES),
        reminder_times=list(REMINDER_TIMES),
        new_phrases_per_day=list(NEW_PHRASES_PER_DAY),
        appearances=_keyed("settings.appearance", APPEARANCES, with_hint=False),
        defaults=DEFAULTS,
    )


def _one_of[T](allowed: tuple[T, ...]) -> Callable[[T], T]:
    def check(value: T) -> T:
        if value not in allowed:
            raise ValueError(f"must be one of {', '.join(map(str, allowed))}")
        return value

    return check


ExplanationLang = Annotated[str, AfterValidator(_one_of(LANGUAGE_IDS))]
Industry = Annotated[str, AfterValidator(_one_of(INDUSTRIES))]
Role = Annotated[str, AfterValidator(_one_of(ROLES))]
Goal = Annotated[str, AfterValidator(_one_of(GOALS))]
Appearance = Annotated[str, AfterValidator(_one_of(APPEARANCES))]
SessionMinutes = Annotated[int, AfterValidator(_one_of(SESSION_MINUTES))]
ReminderTime = Annotated[str | None, AfterValidator(_one_of(REMINDER_TIMES))]
NewPhrasesPerDay = Annotated[int, AfterValidator(_one_of(NEW_PHRASES_PER_DAY))]


def sql_in(column: str, allowed: tuple[object, ...]) -> str:
    values = ", ".join(repr(value) for value in allowed if value is not None)
    return f"{column} IN ({values})"
