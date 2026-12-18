import sys
import uuid
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.container import build_container
from app.core.security import normalize_email
from app.modules.account.models import User
from app.modules.content import service as content
from app.modules.practice.models import PracticeRun
from app.modules.tenses.models import UnitProgress
from tests.e2e_support.local_guard import local_settings


def seed(email: str, done: int, fails: int) -> None:
    container = build_container(local_settings())
    try:
        with container.session_factory() as db:
            now = container.clock.now()
            earlier = now - timedelta(days=1)
            user_id = db.scalars(select(User.id).where(User.email == email)).one()
            units = content.tense_units(db, content.catalog(db, is_production=False))
            for unit in units[:done]:
                db.add(progress(user_id, unit, earlier, use_seen=True))
                db.add(run(user_id, unit, "passed", len(unit.practice_ids), earlier))
            if fails and done < len(units):
                unit = units[done]
                db.add(progress(user_id, unit, earlier, use_seen=False))
                db.add_all(run(user_id, unit, "failed", 0, earlier) for _ in range(fails))
            db.commit()
    finally:
        container.close()


def progress(user_id: uuid.UUID, unit: content.Unit, at: datetime, use_seen: bool) -> UnitProgress:
    return UnitProgress(
        user_id=user_id,
        unit_id=unit.id,
        concept_at=at,
        examples_at=at,
        use_seen_at=at if use_seen else None,
        updated_at=at,
    )


def run(user_id: uuid.UUID, unit: content.Unit, status: str, right: int, at: datetime) -> PracticeRun:
    return PracticeRun(
        user_id=user_id,
        kind="unit",
        ref=unit.id,
        item_ids=list(unit.practice_ids),
        status=status,
        right_count=right,
        started_at=at,
        finished_at=at,
    )


if __name__ == "__main__":
    seed(normalize_email(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]))
