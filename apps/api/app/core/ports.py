from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    text: str
    html: str


class EmailSender(Protocol):
    def send(self, email: Email) -> None: ...


class Clock(Protocol):
    def now(self) -> datetime: ...


class JobQueue(Protocol):
    def enqueue(self, job: Callable[[], object]) -> None: ...
