import dataclasses
import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import FixedClock, MemorySender
from app.core.container import Container
from app.main import create_app
from app.modules.emails import service as emails
from tests.conftest import client_with
from tests.support import EMAIL, ORIGIN


@pytest.fixture
def worker(container: Container, clock: FixedClock, sender: MemorySender) -> TestClient:
    settings = container.settings.model_copy(update={"jobs_endpoint": True})
    app = create_app(dataclasses.replace(container, settings=settings, clock=clock, sender=sender))
    return TestClient(app, headers={"Origin": ORIGIN})


def sqs(*jobs: Any) -> dict[str, Any]:
    return {
        "Records": [
            {"messageId": f"m{index}", "body": json.dumps({"job": job}), "eventSource": "aws:sqs"}
            for index, job in enumerate(jobs)
        ]
    }


def queue_mail(db: Session, clock: FixedClock) -> None:
    emails.queue(db, "email.waitlist", EMAIL, {}, clock.now())
    db.commit()


def test_spec009_events_route_exists_only_on_the_worker(
    container: Container, clock: FixedClock, sender: MemorySender
) -> None:
    api = client_with(container, container.settings, clock, sender)

    assert api.post("/events", json=sqs("drain-outbox")).status_code in {404, 405}


def test_spec009_an_sqs_message_drains_the_outbox(
    worker: TestClient, db: Session, clock: FixedClock, sender: MemorySender
) -> None:
    queue_mail(db, clock)

    response = worker.post("/events", json=sqs("drain-outbox"))

    assert response.json() == {"batchItemFailures": []}
    assert [email.to for email in sender.sent] == [EMAIL]


def test_spec009_a_repeated_message_sends_nothing_twice(
    worker: TestClient, db: Session, clock: FixedClock, sender: MemorySender
) -> None:
    queue_mail(db, clock)

    worker.post("/events", json=sqs("drain-outbox", "drain-outbox"))

    assert len(sender.sent) == 1


def test_spec009_an_unknown_job_is_a_batch_item_failure(worker: TestClient) -> None:
    response = worker.post("/events", json=sqs("drain-outbox", "rm -rf"))

    assert response.json() == {"batchItemFailures": [{"itemIdentifier": "m1"}]}


def test_spec009_a_scheduler_event_runs_the_named_job(worker: TestClient) -> None:
    assert worker.post("/events", json={"job": "cleanup"}).json() == {"ok": True}


def test_spec009_a_refused_job_is_logged_and_not_ok(
    container: Container, clock: FixedClock, sender: MemorySender, caplog: pytest.LogCaptureFixture
) -> None:
    settings = container.settings.model_copy(
        update={"jobs_endpoint": True, "reminder_link_key": SecretStr("")}
    )
    app = create_app(dataclasses.replace(container, settings=settings, clock=clock, sender=sender))

    response = TestClient(app, headers={"Origin": ORIGIN}).post("/events", json={"job": "remind"})

    assert response.json() == {"ok": False}
    assert "job failed job=remind error=JobRefusedError" in caplog.text
