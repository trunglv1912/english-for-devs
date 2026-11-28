import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import MemorySender
from tests.support import OTHER_EMAIL, sign_in

LAN = {"name": "Lan Pham", "email": "lan.pham@example.com"}


@pytest.fixture
def learner(client: TestClient, db: Session, sender: MemorySender) -> TestClient:
    sign_in(client, db, sender)
    return client


@pytest.fixture
def stranger(other_client: TestClient, db: Session, sender: MemorySender) -> TestClient:
    sign_in(other_client, db, sender, OTHER_EMAIL)
    return other_client


def add(client: TestClient, body: dict[str, str]) -> dict[str, str]:
    response = client.post("/api/me/teachers", json=body)
    assert response.status_code == 201, response.text
    return dict(response.json())


def test_ac10_5_teacher_contact_add_edit_remove(learner: TestClient) -> None:
    teacher = add(learner, {"name": " Lan Pham ", "email": "Lan.Pham@Example.com"})
    assert (teacher["name"], teacher["email"]) == ("Lan Pham", "lan.pham@example.com")

    edited = learner.patch(f"/api/me/teachers/{teacher['id']}", json={"name": "Cô Lan"}).json()
    assert (edited["name"], edited["email"]) == ("Cô Lan", "lan.pham@example.com")
    assert [t["name"] for t in learner.get("/api/me/teachers").json()] == ["Cô Lan"]

    assert learner.delete(f"/api/me/teachers/{teacher['id']}").status_code == 204
    assert learner.get("/api/me/teachers").json() == []


def test_ac10_5_duplicate_teacher_email_is_a_conflict(learner: TestClient) -> None:
    add(learner, LAN)
    second = add(learner, {"name": "Lan", "email": "lan2@example.com"})

    duplicate = learner.post("/api/me/teachers", json={"name": "Again", "email": "LAN.PHAM@example.com"})
    renamed = learner.patch(f"/api/me/teachers/{second['id']}", json={"email": LAN["email"]})

    assert {duplicate.status_code, renamed.status_code} == {409}
    assert duplicate.json()["error"]["code"] == "teacher_exists"


def test_ac10_5_adr009_teachers_of_another_user_are_not_found(
    learner: TestClient, stranger: TestClient
) -> None:
    teacher = add(learner, LAN)
    path = f"/api/me/teachers/{teacher['id']}"

    assert stranger.get("/api/me/teachers").json() == []
    assert stranger.patch(path, json={"name": "Mine now"}).status_code == 404
    assert stranger.delete(path).status_code == 404
    assert learner.get("/api/me/teachers").json()[0]["name"] == "Lan Pham"


def test_ac10_5_same_teacher_can_be_saved_by_two_learners(learner: TestClient, stranger: TestClient) -> None:
    add(learner, LAN)

    assert stranger.post("/api/me/teachers", json=LAN).status_code == 201


def test_ac10_5_unknown_teacher_is_not_found(learner: TestClient) -> None:
    path = f"/api/me/teachers/{uuid.uuid4()}"

    assert learner.patch(path, json={"name": "X"}).status_code == 404
    assert learner.delete(path).status_code == 404


@pytest.mark.parametrize(
    "body",
    [{"name": "", "email": "lan@example.com"}, {"name": "Lan", "email": "nope"}, {"name": "Lan"}],
)
def test_ac10_5_invalid_teacher_is_rejected(learner: TestClient, body: dict[str, str]) -> None:
    assert learner.post("/api/me/teachers", json=body).status_code == 422
