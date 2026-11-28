from datetime import UTC, datetime, timedelta

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.security import hash_token, keyed_hash, new_token, normalize_email
from app.modules.auth import repo
from app.modules.auth import service as auth

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
whitespace = st.text(alphabet=" \t\n", max_size=3)
local_parts = st.from_regex(r"[A-Za-z0-9._%+-]{1,20}", fullmatch=True)
emails = st.builds(
    lambda local, domain: f"{local}@{domain}", local_parts, st.sampled_from(["example.com", "Ex.Example.COM"])
)


@given(email=emails, before=whitespace, after=whitespace)
def test_email_normalisation_ignores_case_and_surrounding_space(email: str, before: str, after: str) -> None:
    normalised = normalize_email(before + email + after)

    assert normalised == normalize_email(email.upper()) == normalize_email(normalised)
    assert normalised == normalised.strip().lower()


@given(token=st.text(min_size=1, max_size=64), other=st.text(min_size=1, max_size=64))
def test_token_hash_is_stable_32_bytes_and_separates_tokens(token: str, other: str) -> None:
    assert hash_token(token) == hash_token(token)
    assert len(hash_token(token)) == 32
    assert (hash_token(token) == hash_token(other)) == (token == other)


@given(
    value=st.text(max_size=64),
    key=st.text(min_size=1, max_size=40),
    other_key=st.text(min_size=1, max_size=40),
)
def test_keyed_hash_depends_on_the_key(value: str, key: str, other_key: str) -> None:
    assert (keyed_hash(key, value) == keyed_hash(other_key, value)) == (key == other_key)
    assert keyed_hash(key, value) != hash_token(value)


def test_new_tokens_are_url_safe_and_unique() -> None:
    tokens = {new_token() for _ in range(500)}

    assert len(tokens) == 500
    assert all(len(token) == 43 and token.replace("-", "").replace("_", "").isalnum() for token in tokens)


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(minutes_ago=st.lists(st.integers(min_value=0, max_value=180), max_size=12))
def test_a4_rate_limit_counts_only_the_last_hour(db: Session, minutes_ago: list[int]) -> None:
    db.execute(text("DELETE FROM auth_attempts"))
    email_hash, ip_hash = b"e" * 32, b"i" * 32
    for minutes in minutes_ago:
        repo.add_attempt(db, email_hash, ip_hash, NOW - timedelta(minutes=minutes))

    in_window = sum(minutes < 60 for minutes in minutes_ago)

    assert auth.is_limited(db, email_hash, ip_hash, NOW) == (in_window >= auth.RATE_LIMIT)
    assert auth.is_limited(db, email_hash, b"other-ip", NOW) == (in_window >= auth.RATE_LIMIT)
    assert auth.is_limited(db, b"other-email", b"other-ip", NOW) is False
    db.rollback()
