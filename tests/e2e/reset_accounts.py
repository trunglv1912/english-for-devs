import os
import sys

from sqlalchemy import delete

from app.core.config import Settings
from app.core.container import build_container
from app.core.security import keyed_hash, normalize_email
from app.modules.account.models import User
from app.modules.auth import service as auth
from app.modules.auth.models import AuthAttempt, LoginToken
from app.modules.emails.models import EmailOutbox


def reset(emails: list[str]) -> None:
    settings = Settings()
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
    if os.environ.get("APP_ENV") not in ("local", "test"):
        sys.exit("reset_accounts.py runs only with APP_ENV=local or APP_ENV=test")
    reset([normalize_email(email) for email in sys.argv[1:]])
