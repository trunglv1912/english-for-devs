import sys

from sqlalchemy import delete

from app.core.container import build_container
from app.core.security import keyed_hash, normalize_email
from app.modules.account.models import User
from app.modules.auth import service as auth
from app.modules.auth.models import AuthAttempt, LoginToken
from app.modules.emails.models import EmailOutbox
from tests.e2e_support.local_guard import local_settings


def reset(emails: list[str]) -> None:
    settings = local_settings()
    container = build_container(settings)
    try:
        with container.session_factory() as db:
            key = settings.auth_hash_key.get_secret_value()
            hashes = [keyed_hash(key, email) for email in emails]
            db.execute(delete(User).where(User.email.in_(emails)))
            db.execute(delete(LoginToken).where(LoginToken.email.in_(emails)))
            db.execute(delete(AuthAttempt).where(AuthAttempt.email_hash.in_(hashes)))
            db.execute(delete(EmailOutbox).where(EmailOutbox.to_email.in_(emails)))
            db.commit()
            for email in emails:
                auth.allow(db, email, container.clock.now())
    finally:
        container.close()


if __name__ == "__main__":
    reset([normalize_email(email) for email in sys.argv[1:]])
