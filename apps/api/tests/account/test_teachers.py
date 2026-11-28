import threading
import uuid
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.core.errors import ApiError
from app.modules.account import service as account
from app.modules.account.schemas import TeacherIn, TeacherUpdate
from tests.support import OTHER_EMAIL, sign_in

LAN = {"name": "Lan Pham", "email": "lan.pham@example.com"}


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


def race(container: Container, *jobs: Callable[[Session], object]) -> list[str]:
    barrier = threading.Barrier(len(jobs))
    outcomes: list[str] = []

    def run(job: Callable[[Session], object]) -> None:
        with container.session_factory() as session:
            barrier.wait()
            try:
                job(session)
                outcomes.append("saved")
            except ApiError as error:
                outcomes.append(error.code.value)

    threads = [threading.Thread(target=run, args=(job,)) for job in jobs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return sorted(outcomes)


def learner_id(db: Session) -> uuid.UUID:
    return uuid.UUID(str(db.scalar(text("SELECT id FROM users"))))


@pytest.mark.usefixtures("learner")
def test_ac10_5_parallel_duplicate_add_is_a_conflict(
    container: Container, db: Session, clock: FixedClock
) -> None:
    owner = learner_id(db)

    def add_lan(session: Session) -> object:
        return account.add_teacher(session, owner, TeacherIn(**LAN), clock.now())

    assert race(container, add_lan, add_lan) == ["saved", "teacher_exists"]


def test_ac10_5_parallel_rename_onto_the_same_email_is_a_conflict(
    learner: TestClient, container: Container, db: Session
) -> None:
    owner = learner_id(db)
    ids = [uuid.UUID(add(learner, {"name": name, "email": f"{name}@example.com"})["id"]) for name in "ab"]

    def rename(teacher_id: uuid.UUID) -> Callable[[Session], object]:
        return lambda session: account.update_teacher(
            session, owner, teacher_id, TeacherUpdate(email=LAN["email"])
        )

    assert race(container, *(rename(teacher_id) for teacher_id in ids)) == ["saved", "teacher_exists"]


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
