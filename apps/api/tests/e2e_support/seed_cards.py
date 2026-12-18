import sys
from datetime import timedelta

from sqlalchemy import select

from app.core.container import build_container
from app.core.security import normalize_email
from app.modules.account.models import User
from app.modules.content import service as content
from app.modules.phrases.models import SrsCard
from tests.e2e_support.local_guard import local_settings


def seed(email: str, count: int, due_in_days: int, lapses: int) -> None:
    container = build_container(local_settings())
    try:
        with container.session_factory() as db:
            now = container.clock.now()
            user_id = db.scalars(select(User.id).where(User.email == email)).one()
            word_ids = content.word_ids(db, content.catalog(db, is_production=False))[:count]
            db.add_all(
                SrsCard(
                    user_id=user_id,
                    item_kind="word",
                    item_id=word_id,
                    introduced_on=(now - timedelta(days=7)).date(),
                    due_at=now + timedelta(days=due_in_days),
                    state=2,
                    stability=3.0,
                    difficulty=5.0,
                    last_review_at=now - timedelta(days=3),
                    reps=lapses + 1,
                    lapses=lapses,
                )
                for word_id in word_ids
            )
            db.commit()
    finally:
        container.close()


if __name__ == "__main__":
    lapses = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    seed(normalize_email(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), lapses)
