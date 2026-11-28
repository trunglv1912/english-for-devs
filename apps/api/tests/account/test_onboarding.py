from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import MemorySender
from tests.support import DEFAULTS, sign_in

ONBOARDING_KEYS = ("explanation_lang", "role", "goal", "session_minutes", "reminder_time")
A9_DEFAULTS = {key: DEFAULTS[key] for key in ONBOARDING_KEYS}


def save(client: TestClient, body: dict[str, Any]) -> dict[str, Any]:
    response = client.patch("/api/me/onboarding", json=body)
    assert response.status_code == 200, response.text
    return dict(response.json())


def test_ac10_2_three_steps_save_and_finish(learner: TestClient) -> None:
    first = save(learner, {"step": 1, "data": {"explanation_lang": "en", "role": "tech_lead"}})
    second = save(learner, {"step": 2, "data": {"goal": "meetings"}})
    third = save(learner, {"step": 3, "data": {"session_minutes": 20, "reminder_time": None}})

    assert [first["onboarding"], second["onboarding"]] == [
        {"step": 2, "done": False},
        {"step": 3, "done": False},
    ]
    assert third["onboarding"] == {"step": 3, "done": True}
    assert {key: third["settings"][key] for key in A9_DEFAULTS} == {
        "explanation_lang": "en",
        "role": "tech_lead",
        "goal": "meetings",
        "session_minutes": 20,
        "reminder_time": None,
    }


def test_a9_skipping_every_step_stores_the_defaults(learner: TestClient) -> None:
    for step in (1, 2, 3):
        me = save(learner, {"step": step, "skip": True})

    assert me["onboarding"]["done"] is True
    assert {key: me["settings"][key] for key in A9_DEFAULTS} == A9_DEFAULTS


def test_a8_skip_on_a_completed_step_keeps_the_saved_answers(learner: TestClient) -> None:
    save(learner, {"step": 1, "data": {"explanation_lang": "en", "role": "other", "role_other": "SRE"}})
    for step in (1, 2, 3):
        me = save(learner, {"step": step, "skip": True})
    finished = save(learner, {"step": 3, "skip": True})

    assert (me["onboarding"]["done"], finished["onboarding"]["done"]) == (True, True)
    assert {key: me["settings"][key] for key in ("explanation_lang", "role", "role_other")} == {
        "explanation_lang": "en",
        "role": "other",
        "role_other": "SRE",
    }
    assert {key: me["settings"][key] for key in ("goal", "session_minutes")} == {
        "goal": "clients",
        "session_minutes": 10,
    }
    assert finished["settings"] == me["settings"]


def test_ac10_3_onboarding_drops_other_role_text_with_a_listed_role(learner: TestClient) -> None:
    me = save(
        learner, {"step": 1, "data": {"explanation_lang": "vi", "role": "tech_lead", "role_other": "SRE"}}
    )

    assert me["settings"]["role_other"] is None


def test_a8_sign_in_resumes_at_the_saved_step(
    learner: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    save(learner, {"step": 1, "data": {"explanation_lang": "en", "role": "pm_ba"}})

    assert sign_in(other_client, db, sender) == "onboarding"
    me = other_client.get("/api/me").json()
    assert me["onboarding"] == {"step": 2, "done": False}
    assert me["settings"]["role"] == "pm_ba"


def test_ac10_2_steps_cannot_be_skipped_ahead(learner: TestClient) -> None:
    response = learner.patch("/api/me/onboarding", json={"step": 3, "skip": True})

    assert (response.status_code, response.json()["error"]["code"]) == (409, "onboarding_step_locked")


def test_ac10_2_back_to_an_earlier_step_keeps_progress(learner: TestClient) -> None:
    save(learner, {"step": 1, "skip": True})
    save(learner, {"step": 2, "skip": True})

    me = save(learner, {"step": 1, "data": {"explanation_lang": "en", "role": "other", "role_other": "SRE"}})

    assert me["onboarding"]["step"] == 3
    assert me["settings"]["role_other"] == "SRE"


@pytest.mark.parametrize(
    "body",
    [
        {"step": 1},
        {"step": 1, "skip": True, "data": {"explanation_lang": "vi", "role": "tech_lead"}},
        {"step": 1, "data": {"explanation_lang": "ja", "role": "tech_lead"}},
        {"step": 1, "data": {"explanation_lang": "vi", "role": "ceo"}},
        {"step": 2, "data": {"goal": "fame"}},
        {"step": 3, "data": {"session_minutes": 15, "reminder_time": "21:00"}},
        {"step": 3, "data": {"session_minutes": 10, "reminder_time": "22:00"}},
        {"step": 4, "skip": True},
        {"step": 2, "data": {"goal": "clients", "masking": False}},
    ],
)
def test_ac10_2_invalid_onboarding_input_is_rejected(learner: TestClient, body: dict[str, Any]) -> None:
    response = learner.patch("/api/me/onboarding", json=body)

    assert (response.status_code, response.json()["error"]["code"]) == (422, "invalid_request")
