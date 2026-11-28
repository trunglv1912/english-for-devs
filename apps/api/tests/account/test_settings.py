from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import MemorySender
from tests.support import EMAIL, sign_in


@pytest.fixture
def learner(client: TestClient, db: Session, sender: MemorySender) -> TestClient:
    sign_in(client, db, sender)
    return client


def patch(client: TestClient, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    response = client.patch("/api/me/settings", json=body)
    return response.status_code, dict(response.json())


def test_ac10_4_ac10_7_new_account_settings_defaults(learner: TestClient) -> None:
    me = learner.get("/api/me").json()

    assert me["email"] == EMAIL
    assert me["deletion"] is None
    assert me["settings"] == {
        "explanation_lang": "vi",
        "industry": "software",
        "role": "software_engineer",
        "role_other": None,
        "goal": "clients",
        "session_minutes": 10,
        "reminder_time": "21:00",
        "new_phrases_per_day": 10,
        "appearance": "system",
        "keep_original": False,
        "timezone": "Asia/Ho_Chi_Minh",
    }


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


def test_empty_settings_patch_changes_nothing(learner: TestClient) -> None:
    before = learner.get("/api/me").json()["settings"]

    assert patch(learner, {}) == (200, before)
