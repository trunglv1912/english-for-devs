from sqlalchemy.engine import make_url

from app.core.config import Settings

LOCAL_ENVS = ("local", "test")
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")


def local_settings() -> Settings:
    settings = Settings()
    host = make_url(settings.database_url).host
    if settings.app_env not in LOCAL_ENVS or host not in LOCAL_HOSTS:
        raise SystemExit(f"e2e helpers need a local database (APP_ENV={settings.app_env}, host={host})")
    return settings
