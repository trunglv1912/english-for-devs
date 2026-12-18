import json
import logging
from collections.abc import Callable
from typing import Protocol

from app.core.ports import QueuedJob

log = logging.getLogger("app.jobs")


class SqsClient(Protocol):
    def send_message(self, *, QueueUrl: str, MessageBody: str) -> object: ...  # noqa: N803


def default_client() -> SqsClient:
    import boto3
    from botocore.config import Config

    config = Config(connect_timeout=2, read_timeout=2, retries={"max_attempts": 3, "mode": "standard"})
    client: SqsClient = boto3.client("sqs", config=config)
    return client


class SqsJobQueue:
    def __init__(self, queue_url: str, client: Callable[[], SqsClient] = default_client) -> None:
        self._queue_url = queue_url
        self._make_client = client
        self._client: SqsClient | None = None

    def enqueue(self, name: QueuedJob, run: Callable[[], object]) -> None:
        try:
            self._client = self._client or self._make_client()
            self._client.send_message(QueueUrl=self._queue_url, MessageBody=json.dumps({"job": name}))
        except Exception as error:
            log.warning("job not queued job=%s error=%s", name, type(error).__name__)

    def close(self) -> None:
        return None
