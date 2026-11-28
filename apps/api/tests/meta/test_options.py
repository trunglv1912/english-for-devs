from fastapi.testclient import TestClient


def test_ac10_6_explanation_languages_come_from_data(client: TestClient) -> None:
    options = client.get("/api/meta/options").json()

    assert options["explanation_languages"] == [
        {"id": "vi", "label": "Tiếng Việt", "lang": "vi"},
        {"id": "en", "label": "English only", "lang": "en"},
    ]


def test_s13_s14_option_lists_match_the_boards(client: TestClient) -> None:
    options = client.get("/api/meta/options").json()

    assert [role["id"] for role in options["roles"]] == [
        "software_engineer",
        "qa_engineer",
        "tech_lead",
        "pm_ba",
        "other",
    ]
    assert [goal["id"] for goal in options["goals"]] == ["clients", "team_messages", "meetings", "career"]
    assert options["session_minutes"] == [10, 20]
    assert options["reminder_times"] == ["20:30", "21:00", "21:30", None]
    assert options["new_phrases_per_day"] == [5, 10, 20]
    assert [item["id"] for item in options["appearances"]] == ["system", "light", "dark"]
    assert options["roles"][0] == {
        "id": "software_engineer",
        "label_key": "onboarding.role.softwareEngineer",
        "hint_key": "onboarding.role.softwareEngineer.hint",
    }


def test_a9_br08_defaults(client: TestClient) -> None:
    defaults = client.get("/api/meta/options").json()["defaults"]

    assert defaults == {
        "explanation_lang": "vi",
        "industry": "software",
        "role": "software_engineer",
        "goal": "clients",
        "session_minutes": 10,
        "reminder_time": "21:00",
        "new_phrases_per_day": 10,
        "appearance": "system",
        "keep_original": False,
        "timezone": "Asia/Ho_Chi_Minh",
    }
