from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

CONTENT_DIR = Path(__file__).resolve().parents[4] / "content" / "pack"
LOCAL_HASH_KEY = "local-only-auth-hash-key-not-secret"
SAFE_TO_RELAX = ("local", "test")
MIN_SECRET = 32
JOB_STATEMENT_TIMEOUT_MS = 60_000


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_ignore_empty=True, extra="ignore", frozen=True, hide_input_in_errors=True
    )

    app_env: Literal["local", "test", "staging", "production"]
    database_url: str = "postgresql+psycopg://efd:efd@127.0.0.1:5432/efd"
    app_origin: str = "http://127.0.0.1:3000"
    smtp_host: str = "127.0.0.1"
    smtp_port: int = 1025
    smtp_starttls: bool = False
    smtp_username: str = ""
    smtp_password: SecretStr | None = None
    mail_from: str = "hello@example.com"
    email_provider: Literal["smtp", "memory"] = "smtp"
    session_cookie_secure: bool = False
    trust_proxy_secret: SecretStr = SecretStr("")
    web_dist: Path | None = None
    content_dir: Path = CONTENT_DIR
    product_name: str = "Clearline"
    auth_hash_key: SecretStr = SecretStr(LOCAL_HASH_KEY)
    reminder_link_key: SecretStr = SecretStr("")
    db_statement_timeout_ms: int = Field(default=5000, gt=0)
    db_lock_timeout_ms: int = Field(default=3000, gt=0)
    db_connect_timeout_s: int = Field(default=5, gt=0)
    db_pool_overflow: int = Field(default=4, ge=0)
    job_queue: Literal["thread", "sqs"] = "thread"
    jobs_queue_url: str = ""
    jobs_endpoint: bool = False

    @model_validator(mode="after")
    def smtp_credentials_come_together(self) -> Self:
        if bool(self.smtp_username) != (self.smtp_password is not None):
            raise ValueError("SMTP_USERNAME and SMTP_PASSWORD must be set together")
        return self

    @model_validator(mode="after")
    def sqs_needs_a_queue(self) -> Self:
        if self.job_queue == "sqs" and not self.jobs_queue_url:
            raise ValueError("JOBS_QUEUE_URL must be set when JOB_QUEUE is sqs")
        return self

    @model_validator(mode="after")
    def refuse_unsafe_config(self) -> Self:
        if self.app_env in SAFE_TO_RELAX:
            return self
        problems = [
            name
            for name, unsafe in (
                ("SESSION_COOKIE_SECURE must be true", not self.session_cookie_secure),
                ("APP_ORIGIN must be https", not self.app_origin.startswith("https://")),
                ("WEB_DIST must be empty", self.web_dist is not None),
                ("EMAIL_PROVIDER must be smtp", self.email_provider != "smtp"),
                ("SMTP_STARTTLS must be true", not self.smtp_starttls),
                ("JOB_QUEUE must be sqs in production", self.is_production and self.job_queue != "sqs"),
                ("PRODUCT_NAME must be set", "product_name" not in self.model_fields_set),
                (
                    "AUTH_HASH_KEY must be a secret of 32+ characters",
                    self.auth_hash_key.get_secret_value() == LOCAL_HASH_KEY
                    or len(self.auth_hash_key.get_secret_value()) < MIN_SECRET,
                ),
                (
                    "REMINDER_LINK_KEY must be empty or a secret of 32+ characters, not AUTH_HASH_KEY",
                    bool(self.reminder_link_key.get_secret_value())
                    and (
                        len(self.reminder_link_key.get_secret_value()) < MIN_SECRET
                        or self.reminder_link_key.get_secret_value() == self.auth_hash_key.get_secret_value()
                    ),
                ),
                (
                    "TRUST_PROXY_SECRET must be a secret of 32+ characters",
                    len(self.trust_proxy_secret.get_secret_value()) < MIN_SECRET,
                ),
            )
            if unsafe
        ]
        if problems:
            raise ValueError(f"unsafe config for {self.app_env}: {'; '.join(problems)}")
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def for_jobs(self) -> Self:
        timeout = max(self.db_statement_timeout_ms, JOB_STATEMENT_TIMEOUT_MS)
        return self.model_copy(update={"db_statement_timeout_ms": timeout})

    @property
    def origin(self) -> str:
        return self.app_origin.rstrip("/")
