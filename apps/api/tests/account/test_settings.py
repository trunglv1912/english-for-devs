from typing import Any
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.modules.account.schemas import TIMEZONE_ALIASES
from tests.support import DEFAULTS, EMAIL


def patch(client: TestClient, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    response = client.patch("/api/me/settings", json=body)
    return response.status_code, dict(response.json())


def test_ac10_4_ac10_7_new_account_settings_defaults(learner: TestClient) -> None:
    me = learner.get("/api/me").json()

    assert me["email"] == EMAIL
    assert me["deletion"] is None
    assert me["settings"] == {**DEFAULTS, "role_other": None}


def test_ac10_3_s1_changing_work_settings_touches_nothing_else(learner: TestClient) -> None:
    before = learner.get("/api/me").json()["settings"]

    status, after = patch(learner, {"industry": "software", "role": "qa_engineer", "goal": "career"})

    assert status == 200
    assert after == {**before, "role": "qa_engineer", "goal": "career"}


@pytest.mark.parametrize(
    "change",
    [
        {"explanation_lang": "en"},
        {"appearance": "dark"},
        {"appearance": "light"},
        {"keep_original": True},
        {"reminder_time": None},
        {"reminder_time": "20:30"},
        {"new_phrases_per_day": 20},
        {"session_minutes": 20},
        {"timezone": "Asia/Singapore"},
    ],
)
def test_ac10_4_ac10_6_ac10_7_each_setting_is_saved_per_account(
    learner: TestClient, change: dict[str, Any]
) -> None:
    assert patch(learner, change)[0] == 200

    settings = learner.get("/api/me").json()["settings"]
    assert {key: settings[key] for key in change} == change


@pytest.mark.parametrize(
    "change",
    [
        {"explanation_lang": "ko"},
        {"industry": "banking"},
        {"appearance": "sepia"},
        {"new_phrases_per_day": 7},
        {"reminder_time": "9pm"},
        {"timezone": "Mars/Base"},
        {"role": None},
        {"keep_original": None},
        {"masking": False},
        {"role_other": "x" * 81},
    ],
)
def test_ac10_3_br15_invalid_or_unknown_settings_are_rejected(
    learner: TestClient, change: dict[str, Any]
) -> None:
    status, body = patch(learner, change)

    assert (status, body["error"]["code"]) == (422, "invalid_request")


@pytest.mark.parametrize(
    ("reported", "stored"),
    [
        ("Asia/Saigon", "Asia/Ho_Chi_Minh"),
        ("Asia/Calcutta", "Asia/Kolkata"),
        ("Asia/Katmandu", "Asia/Kathmandu"),
        ("America/Buenos_Aires", "America/Argentina/Buenos_Aires"),
        ("Europe/Kiev", "Europe/Kyiv"),
        ("Asia/Ho_Chi_Minh", "Asia/Ho_Chi_Minh"),
        ("UTC", "UTC"),
    ],
)
def test_ac10_4_legacy_browser_time_zones_are_stored_canonical(
    learner: TestClient, reported: str, stored: str
) -> None:
    status, settings = patch(learner, {"timezone": reported})

    assert (status, settings["timezone"]) == (200, stored)
    assert ZoneInfo(settings["timezone"]).key == stored


def test_every_time_zone_alias_points_at_a_loadable_zone() -> None:
    assert [name for name in TIMEZONE_ALIASES.values() if ZoneInfo(name).key != name] == []


@pytest.mark.parametrize(
    "garbage",
    [
        "garbage",
        "Asia",
        "../etc/passwd",
        "/etc/localtime",
        "Asia/./Saigon",
        "zone.tab",
        "",
        "Asia/Ho_Chi_Minh\x00",
        "localtime",
        "posixrules",
        "A" * 65,
    ],
)
def test_garbage_and_path_like_time_zones_are_rejected(learner: TestClient, garbage: str) -> None:
    status, body = patch(learner, {"timezone": garbage})

    assert (status, body["error"]) == (
        422,
        {"code": "invalid_request", "message": "invalid fields: body.timezone"},
    )


def test_ac10_3_choosing_a_listed_role_clears_the_other_role_text(learner: TestClient) -> None:
    assert patch(learner, {"role": "other", "role_other": "SRE"})[1]["role_other"] == "SRE"

    status, after = patch(learner, {"role": "tech_lead"})

    assert (status, after["role"], after["role_other"]) == (200, "tech_lead", None)


def test_ac10_3_other_role_text_is_dropped_with_a_listed_role(learner: TestClient) -> None:
    status, after = patch(learner, {"role": "qa_engineer", "role_other": "SRE"})

    assert (status, after["role_other"]) == (200, None)


def test_ac10_3_other_role_text_alone_needs_the_stored_role_other(learner: TestClient) -> None:
    assert patch(learner, {"role_other": "SRE"})[1]["role_other"] is None

    patch(learner, {"role": "other", "role_other": "SRE"})
    assert patch(learner, {"role_other": "Platform"})[1]["role_other"] == "Platform"


def test_empty_settings_patch_changes_nothing(learner: TestClient) -> None:
    before = learner.get("/api/me").json()["settings"]

    assert patch(learner, {}) == (200, before)
