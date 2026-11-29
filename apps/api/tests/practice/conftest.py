import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.adapters.memory.fakes import MemorySender
from tests.support import onboard


@pytest.fixture
def learner(client: TestClient, db: Session, sender: MemorySender, seeded: dict[str, int]) -> TestClient:
    onboard(client, db, sender)
    return client
