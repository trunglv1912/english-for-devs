import json

import pytest

from app.adapters.aws.sqs import SqsJobQueue
from app.adapters.memory.fakes import RecordingSqs
from app.core.container import build_jobs
from tests.support import production

QUEUE_URL = "https://sqs.ap-southeast-1.amazonaws.com/000000000000/jobs"


def test_spec009_sqs_queue_sends_only_the_job_name() -> None:
    client = RecordingSqs()
    ran: list[str] = []

    SqsJobQueue(QUEUE_URL, lambda: client).enqueue("drain-outbox", lambda: ran.append("in process"))

    assert client.sent == [{"QueueUrl": QUEUE_URL, "MessageBody": json.dumps({"job": "drain-outbox"})}]
    assert ran == []


def test_spec009_a_failed_send_is_logged_not_raised(caplog: pytest.LogCaptureFixture) -> None:
    queue = SqsJobQueue(QUEUE_URL, lambda: RecordingSqs(error=ConnectionError("down")))

    queue.enqueue("drain-outbox", lambda: None)

    assert "job not queued job=drain-outbox error=ConnectionError" in caplog.text


def test_spec009_production_uses_sqs() -> None:
    assert isinstance(build_jobs(production()), SqsJobQueue)
