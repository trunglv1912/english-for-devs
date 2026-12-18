import sys
from datetime import timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.core.container import build_container
from app.core.security import normalize_email
from app.core.studyday import study_day
from app.modules.account.models import User, UserSettings
from app.modules.study.models import StudySession
from tests.e2e_support.local_guard import local_settings


def seed(email: str, days: list[str]) -> None:
    container = build_container(local_settings())
    try:
        with container.session_factory() as db:
            now = container.clock.now()
            user_id = db.scalars(select(User.id).where(User.email == email)).one()
            zone = ZoneInfo(
                db.scalars(select(UserSettings.timezone).where(UserSettings.user_id == user_id)).one()
            )
            today = study_day(now, zone)
            for day in days:
                back = int(day.rstrip("q"))
                at = now - timedelta(days=back)
                db.add(
                    StudySession(
                        user_id=user_id,
                        study_day=today - timedelta(days=back),
                        minutes=10,
                        status="finished",
                        kind="quick" if day.endswith("q") else "full",
                        steps=[],
                        started_at=at,
                        finished_at=at,
                    )
                )
            db.commit()
    finally:
        container.close()


if __name__ == "__main__":
    seed(normalize_email(sys.argv[1]), sys.argv[2].split(","))
