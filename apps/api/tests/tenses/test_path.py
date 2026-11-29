from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from tests.conftest import client_with
from tests.support import (
    OTHER_EMAIL,
    ack,
    onboard,
    pass_unit,
    production,
    run_practice,
    sign_in,
    start_practice,
)

FIRST, SECOND, THIRD = "A2-T-01", "A2-T-02", "A2-T-03"
UNIT_KEYS = {
    "id",
    "level",
    "number",
    "title",
    "goal",
    "state",
    "step",
    "steps",
    "lesson",
    "practice",
    "use",
    "unlock",
}


def get_path(client: TestClient) -> dict[str, Any]:
    response = client.get("/api/tenses/path")
    assert response.status_code == 200, response.text
    return dict(response.json())


def get_unit(client: TestClient, unit_id: str) -> dict[str, Any]:
    response = client.get(f"/api/tenses/units/{unit_id}")
    assert response.status_code == 200, response.text
    return dict(response.json())


def states(client: TestClient) -> list[str]:
    return [unit["state"] for unit in get_path(client)["units"]]


def steps_done(unit: dict[str, Any]) -> list[bool]:
    return [step["done"] for step in unit["steps"]]


def error(response: Any) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def test_ac05_1_br27_the_path_runs_a2_to_c1_with_the_first_unit_open(learner: TestClient) -> None:
    data = get_path(learner)

    assert (data["done"], data["total"], data["current"]) == (0, 21, FIRST)
    assert [unit["number"] for unit in data["units"]] == list(range(1, 22))
    assert [unit["level"] for unit in data["units"]] == ["A2"] * 5 + ["B1"] * 6 + ["B2"] * 7 + ["C1"] * 3
    assert data["units"][0] == {
        "id": FIRST,
        "level": "A2",
        "number": 1,
        "title": "Past Simple: regular and irregular",
        "state": "current",
        "step": 1,
    }
    assert {unit["state"] for unit in data["units"][1:]} == {"locked"}
    assert {unit["step"] for unit in data["units"][1:]} == {None}


def test_ac05_1_a_locked_unit_is_409(learner: TestClient) -> None:
    responses = [
        learner.get(f"/api/tenses/units/{SECOND}"),
        ack(learner, SECOND, 1),
        learner.post(f"/api/tenses/units/{SECOND}/practice"),
    ]

    assert [error(response) for response in responses] == [(409, "unit_locked")] * 3


def test_ac05_1_an_unknown_or_off_path_unit_is_404(learner: TestClient) -> None:
    for unit_id in ("A1-T-01", "A2-PT-01", "nope"):
        assert error(learner.get(f"/api/tenses/units/{unit_id}")) == (404, "not_found")


def test_ac05_1_d25_the_unit_carries_its_lesson_and_four_steps(learner: TestClient) -> None:
    unit = get_unit(learner, FIRST)

    assert set(unit) == UNIT_KEYS
    assert (unit["number"], unit["level"], unit["state"], unit["step"]) == (1, "A2", "current", 1)
    assert unit["steps"] == [
        {"n": 1, "key": "concept", "done": False},
        {"n": 2, "key": "examples", "done": False},
        {"n": 3, "key": "practice", "done": False},
        {"n": 4, "key": "use", "done": False},
    ]
    lesson = unit["lesson"]
    assert all(lesson[key] for key in ("rule_en", "rule_vi", "form", "examples"))
    assert set(lesson["mistakes"][0]) == {"wrong", "right", "why_vi"}
    assert lesson["pairs"] == []
    assert unit["practice"] == {"count": 3, "passed": False, "fails": 0, "best": None, "run": None}
    assert unit["use"]["seen"] is False
    assert unit["use"]["prompt"]
    assert unit["unlock"] == {
        "practice_ok": False,
        "real_use_ok": False,
        "next": {"id": SECOND, "title": "Past Continuous"},
    }


def test_ac05_1_steps_complete_in_order_and_a_repeat_is_200(learner: TestClient) -> None:
    early = [
        ack(learner, FIRST, 2),
        ack(learner, FIRST, 4),
        learner.post(f"/api/tenses/units/{FIRST}/practice"),
    ]
    first = ack(learner, FIRST, 1)
    repeat = ack(learner, FIRST, 1)
    second = ack(learner, FIRST, 2)
    use_too_early = ack(learner, FIRST, 4)

    assert [error(response) for response in early] == [(409, "step_out_of_order")] * 3
    assert first.status_code == repeat.status_code == second.status_code == 200
    assert repeat.json() == first.json()
    assert steps_done(second.json()) == [True, True, False, False]
    assert second.json()["step"] == 3
    assert error(use_too_early) == (409, "step_out_of_order")


@pytest.mark.parametrize("step", [0, 3, 5])
def test_ac05_1_step_3_and_unknown_steps_cannot_be_acknowledged(learner: TestClient, step: int) -> None:
    assert error(ack(learner, FIRST, step)) == (422, "invalid_request")


def test_ac05_2_a_passed_run_opens_the_next_unit(learner: TestClient, db: Session) -> None:
    run = run_practice(learner, db, FIRST)

    unit = get_unit(learner, FIRST)
    assert (run["status"], run["right"], run["total"]) == ("passed", 3, 3)
    assert steps_done(unit) == [True, True, True, False]
    assert unit["practice"] == {
        "count": 3,
        "passed": True,
        "fails": 0,
        "best": {"right": 3, "total": 3},
        "run": None,
    }
    assert unit["unlock"]["practice_ok"] is True
    assert unit["unlock"]["real_use_ok"] is False
    assert (unit["state"], unit["step"]) == ("current", 4)
    assert states(learner)[:3] == ["current", "open", "locked"]
    assert get_unit(learner, SECOND)["state"] == "open"


def test_ac05_2_a_failed_run_keeps_the_next_unit_locked(learner: TestClient, db: Session) -> None:
    run = run_practice(learner, db, FIRST, right=2)

    unit = get_unit(learner, FIRST)
    assert (run["status"], run["right"], run["total"]) == ("failed", 2, 3)
    assert unit["practice"]["fails"] == 1
    assert unit["practice"]["best"] == {"right": 2, "total": 3}
    assert steps_done(unit) == [True, True, False, False]
    assert states(learner)[1] == "locked"


def test_ac05_2_the_last_step_finishes_the_unit_and_moves_current(learner: TestClient, db: Session) -> None:
    pass_unit(learner, db, FIRST)

    data = get_path(learner)
    unit = get_unit(learner, FIRST)
    assert (data["done"], data["current"]) == (1, SECOND)
    assert [entry["state"] for entry in data["units"][:3]] == ["done", "current", "locked"]
    assert (unit["state"], unit["step"], unit["use"]["seen"]) == ("done", None, True)


def test_ac05_3_a_done_unit_can_be_reread_and_practised_again(learner: TestClient, db: Session) -> None:
    pass_unit(learner, db, FIRST)

    reread = [ack(learner, FIRST, step) for step in (1, 2, 4)]
    again = run_practice(learner, db, FIRST, right=0)

    assert {response.status_code for response in reread} == {200}
    assert again["status"] == "failed"
    unit = get_unit(learner, FIRST)
    assert (unit["state"], unit["practice"]["passed"], unit["practice"]["fails"]) == ("done", True, 1)
    assert unit["practice"]["best"] == {"right": 3, "total": 3}
    assert states(learner)[:2] == ["done", "current"]
    assert get_unit(learner, SECOND)["state"] == "current"


def test_l5_three_failed_runs_count_and_keep_the_next_unit_locked(learner: TestClient, db: Session) -> None:
    for _ in range(3):
        assert run_practice(learner, db, FIRST, right=1)["status"] == "failed"

    unit = get_unit(learner, FIRST)
    assert (unit["practice"]["fails"], unit["practice"]["passed"]) == (3, False)
    assert states(learner)[1] == "locked"


def test_ac05_1_practice_returns_the_active_run_until_it_finishes(learner: TestClient) -> None:
    ack(learner, FIRST, 1)
    ack(learner, FIRST, 2)

    first = start_practice(learner, FIRST)
    again = start_practice(learner, FIRST, status=200)

    assert again == first
    assert get_unit(learner, FIRST)["practice"]["run"] == first
    assert (first["status"], first["total"], first["done"], first["position"]) == ("active", 3, 0, 1)


def test_br14_production_serves_only_approved_units_and_items(
    container: Container, db: Session, clock: FixedClock, seeded: dict[str, int]
) -> None:
    db.execute(
        text("UPDATE content_units SET status = 'approved' WHERE id IN (:a, :b)"), {"a": SECOND, "b": THIRD}
    )
    db.execute(text("UPDATE content_practice_items SET status = 'approved' WHERE id = 'A2-T-03-P01'"))
    db.commit()
    sender = MemorySender()
    client = client_with(container, production(), clock, sender, base_url="https://testserver")
    onboard(client, db, sender)

    data = get_path(client)
    ack(client, SECOND, 1)
    ack(client, SECOND, 2)
    empty = client.post(f"/api/tenses/units/{SECOND}/practice")

    assert [unit["id"] for unit in data["units"]] == [SECOND, THIRD]
    assert get_unit(client, SECOND)["practice"]["count"] == 0
    assert error(empty) == (409, "nothing_to_study")
    assert error(client.get(f"/api/tenses/units/{FIRST}")) == (404, "not_found")


def test_br27_without_tense_units_the_path_is_empty(learner: TestClient, db: Session) -> None:
    db.execute(text("UPDATE content_units SET status = 'retired'"))
    db.commit()

    assert get_path(learner) == {"done": 0, "total": 0, "current": None, "units": []}


def test_nfr08_another_learner_s_progress_and_runs_stay_theirs(
    learner: TestClient, other_client: TestClient, db: Session, sender: MemorySender
) -> None:
    pass_unit(learner, db, FIRST)
    ack(learner, SECOND, 1)
    ack(learner, SECOND, 2)
    mine = start_practice(learner, SECOND)
    onboard(other_client, db, sender, OTHER_EMAIL)

    theirs = get_unit(other_client, FIRST)

    assert states(other_client)[:2] == ["current", "locked"]
    assert steps_done(theirs) == [False, False, False, False]
    assert theirs["practice"] == {"count": 3, "passed": False, "fails": 0, "best": None, "run": None}
    assert error(other_client.get(f"/api/tenses/units/{SECOND}")) == (409, "unit_locked")
    assert other_client.get(f"/api/practice/runs/{mine['id']}").status_code == 404


def test_403_tense_routes_need_a_finished_onboarding(
    client: TestClient, db: Session, sender: MemorySender, seeded: dict[str, int]
) -> None:
    sign_in(client, db, sender)

    responses = [
        client.get("/api/tenses/path"),
        client.get(f"/api/tenses/units/{FIRST}"),
        ack(client, FIRST, 1),
        client.post(f"/api/tenses/units/{FIRST}/practice"),
    ]

    assert [error(response) for response in responses] == [(403, "onboarding_required")] * 4


def test_tense_routes_need_a_session(client: TestClient) -> None:
    assert client.get("/api/tenses/path").status_code == 401
