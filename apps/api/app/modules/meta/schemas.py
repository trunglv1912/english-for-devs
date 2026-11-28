from typing import Literal

from pydantic import BaseModel


class HealthOut(BaseModel):
    status: Literal["ok"]


class LanguageOption(BaseModel):
    id: str
    label: str
    lang: str


class KeyedOption(BaseModel):
    id: str
    label_key: str
    hint_key: str | None


class Defaults(BaseModel):
    explanation_lang: str
    industry: str
    role: str
    goal: str
    session_minutes: int
    reminder_time: str | None
    new_phrases_per_day: int
    appearance: str
    keep_original: bool
    timezone: str


class OptionsOut(BaseModel):
    explanation_languages: list[LanguageOption]
    industries: list[KeyedOption]
    roles: list[KeyedOption]
    goals: list[KeyedOption]
    session_minutes: list[int]
    reminder_times: list[str | None]
    new_phrases_per_day: list[int]
    appearances: list[KeyedOption]
    defaults: Defaults
