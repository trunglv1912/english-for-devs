import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, Engine, create_engine, func, insert, make_url, text, update
from sqlalchemy.exc import IntegrityError

from app.models import metadata
from app.modules.auth import models as auth_models
from app.modules.content import models as content_models
from app.modules.emails import models as email_models
from app.modules.meta import service as meta
from app.modules.phrases import models as phrase_models
from app.modules.practice import models as practice_models
from app.modules.study import models as study_models
from tests.support import TEST_DATABASE_URL, alembic_config, public_tables

FILE_NAME = re.compile(r"^\d{8}_\d{4}_[a-z0-9_]+\.py$")
NAME_PREFIXES = ("pk_", "uq_", "ix_", "fk_", "ck_")
SCRATCH_DB = f"{make_url(TEST_DATABASE_URL).database}_migrations"


def scripts() -> ScriptDirectory:
    return ScriptDirectory.from_config(alembic_config(TEST_DATABASE_URL))


def test_m2_exactly_one_head() -> None:
    assert len(scripts().get_heads()) == 1


def test_m6_revision_file_names_follow_the_template() -> None:
    names = [revision.path.rsplit("/", 1)[-1] for revision in scripts().walk_revisions()]

    assert names
    assert all(FILE_NAME.match(name) for name in names), names


def test_m4_every_revision_has_a_real_downgrade() -> None:
    for revision in scripts().walk_revisions():
        tree = ast.parse(Path(revision.path).read_text(encoding="utf-8"))
        downgrade = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "downgrade")
        assert not all(isinstance(statement, ast.Pass) for statement in downgrade.body), revision.path


def test_m3_models_and_migrations_do_not_drift(engine: Engine) -> None:
    with engine.connect() as connection:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        assert compare_metadata(context, metadata) == []


CONTENT_TABLES = (
    "content_levels",
    "content_units",
    "content_practice_items",
    "content_words",
    "content_placement_items",
)


def option_columns() -> list[tuple[str, str, object]]:
    settings = [
        ("user_settings", column, value)
        for column, options in meta.SETTING_OPTIONS.items()
        for value in options
    ]
    content = [(table, "status", status) for table in CONTENT_TABLES for status in content_models.STATUSES]
    outbox = [("email_outbox", "status", status) for status in email_models.STATUSES]
    tokens = [("login_tokens", "purpose", purpose) for purpose in auth_models.PURPOSES]
    sessions = [
        *(("study_sessions", "minutes", minutes) for minutes in meta.SESSION_MINUTES),
        *(("study_sessions", "status", status) for status in study_models.STATUSES),
        *(("study_sessions", "kind", kind) for kind in study_models.KINDS),
    ]
    cards = [("srs_cards", "item_kind", kind) for kind in phrase_models.ITEM_KINDS]
    runs = [
        *(("practice_runs", "kind", kind) for kind in practice_models.RUN_KINDS),
        *(("practice_runs", "status", status) for status in practice_models.RUN_STATUSES),
    ]
    attempts = [
        *(("practice_attempts", "outcome", outcome) for outcome in practice_models.OUTCOMES),
        *(("practice_attempts", "graded_by", grader) for grader in practice_models.GRADERS),
        *(("practice_attempts", "attempt_no", number) for number in practice_models.ATTEMPT_NOS),
    ]
    return [*settings, *content, *outbox, *tokens, *sessions, *cards, *runs, *attempts]


def coupled(table: str, column: str, value: object) -> dict[str, object]:
    if (table, column) == ("practice_runs", "status"):
        finished_at = None if value == "active" else func.now()
        return {column: value, "finished_at": finished_at, "kind": "set" if value == "done" else "unit"}
    return {column: value}


def one_row_per_checked_table(connection: Connection) -> None:
    tables = metadata.tables
    user_id = connection.scalar(
        insert(tables["users"])
        .values(email="minh.tran@example.com", consent_at=func.now(), consent_version="test")
        .returning(tables["users"].c.id)
    )
    item = {"pack": "software", "order": 1, "status": "draft", "version": 1, "body": {}}
    rows: list[tuple[str, dict[str, object]]] = [
        ("user_settings", {"user_id": user_id}),
        (
            "study_sessions",
            {
                "user_id": user_id,
                "study_day": func.current_date(),
                "minutes": 10,
                "steps": [],
                "started_at": func.now(),
            },
        ),
        (
            "srs_cards",
            {
                "user_id": user_id,
                "item_kind": "word",
                "item_id": "W1",
                "introduced_on": func.current_date(),
                "due_at": func.now(),
            },
        ),
        (
            "content_packs",
            {"pack": "software", "version": "0", "status": "draft", "loaded_at": func.now(), "manifest": {}},
        ),
        ("content_levels", {**item, "id": "A1"}),
        ("content_units", {**item, "id": "A1-T-01", "level": "A1", "kind": "tense"}),
        ("content_practice_items", {**item, "id": "P1", "level": "A1", "unit_id": "A1-T-01", "type": "mcq"}),
        ("content_words", {**item, "id": "W1", "level": "A1", "topic": "standup"}),
        ("content_placement_items", {**item, "id": "PL1", "level": "A1", "type": "mcq"}),
        ("email_outbox", {"template": "email.waitlist", "to_email": "minh.tran@example.com", "payload": {}}),
        (
            "login_tokens",
            {
                "token_hash": b"t" * 32,
                "email": "minh.tran@example.com",
                "purpose": "sign_in",
                "expires_at": func.now(),
            },
        ),
    ]
    for table, values in rows:
        connection.execute(insert(tables[table]).values(values))
    run_id = connection.scalar(
        insert(tables["practice_runs"])
        .values(user_id=user_id, kind="unit", ref="A2-T-01", item_ids=[], started_at=func.now())
        .returning(tables["practice_runs"].c.id)
    )
    attempt = {
        "user_id": user_id,
        "run_id": run_id,
        "item_id": "A2-T-01-P01",
        "item_version": 1,
        "answer": "shipped",
        "outcome": "right",
        "graded_by": "rule",
        "answered_at": func.now(),
    }
    connection.execute(insert(tables["practice_attempts"]).values(attempt))


def test_m3_every_option_value_passes_the_migrated_checks(engine: Engine) -> None:
    rejected = []
    with engine.connect() as connection:
        one_row_per_checked_table(connection)
        for table, column, value in option_columns():
            savepoint = connection.begin_nested()
            try:
                connection.execute(update(metadata.tables[table]).values(coupled(table, column, value)))
                savepoint.commit()
            except IntegrityError:
                savepoint.rollback()
                rejected.append((table, column, value))
        connection.rollback()

    assert rejected == []


def test_m6_every_constraint_and_index_has_a_conventional_name(engine: Engine) -> None:
    query = text(
        "SELECT conname FROM pg_constraint JOIN pg_namespace n ON n.oid = connamespace "
        "WHERE nspname = 'public' UNION SELECT indexname FROM pg_indexes WHERE schemaname = 'public'"
    )
    with engine.connect() as connection:
        names = [name for name in connection.scalars(query) if name != "alembic_version_pkc"]

    assert names
    assert [name for name in names if not name.startswith(NAME_PREFIXES)] == []


def test_m9_rls_is_enabled_on_every_table(engine: Engine) -> None:
    query = text(
        "SELECT relname, relrowsecurity FROM pg_class "
        "WHERE relnamespace = 'public'::regnamespace AND relkind = 'r' AND relname <> 'alembic_version'"
    )
    with engine.connect() as connection:
        rows = connection.execute(query).all()

    assert len(rows) == len(metadata.tables)
    assert [name for name, secure in rows if not secure] == []


@pytest.fixture
def scratch_url(engine: Engine) -> Iterator[str]:
    admin = engine.execution_options(isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{SCRATCH_DB}"'))
        connection.execute(text(f'CREATE DATABASE "{SCRATCH_DB}"'))
    url = make_url(TEST_DATABASE_URL).set(database=SCRATCH_DB).render_as_string(hide_password=False)
    yield url
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{SCRATCH_DB}" WITH (FORCE)'))


def test_m4_upgrade_downgrade_upgrade_on_an_empty_database(scratch_url: str) -> None:
    config = alembic_config(scratch_url)
    scratch = create_engine(scratch_url)
    try:
        command.upgrade(config, "head")
        assert len(public_tables(scratch)) > 1
        command.downgrade(config, "base")
        assert public_tables(scratch) == ["alembic_version"]
        command.upgrade(config, "head")
        assert "users" in public_tables(scratch)
    finally:
        scratch.dispose()


SET_RUNS = "b3d5a8e1c7f2"
SUSPENDED_AT = "e4a7c2d9b6f1"
HABIT = "e4a7c2b9d1f6"


def downgrade_past(config: Config, revision: str) -> None:
    command.downgrade(config, str(scripts().get_revision(revision).down_revision))


def test_m4_downgrade_removes_set_runs_and_second_tries(scratch_url: str) -> None:
    config = alembic_config(scratch_url)
    scratch = create_engine(scratch_url)
    try:
        command.upgrade(config, "head")
        with scratch.begin() as connection:
            one_row_per_checked_table(connection)
            user_id = connection.scalar(text("SELECT id FROM users"))
            run_id = connection.scalar(
                text(
                    "INSERT INTO practice_runs (user_id, kind, ref, item_ids, started_at)"
                    " VALUES (:user, 'set', 'B1', '[]', now()) RETURNING id"
                ),
                {"user": user_id},
            )
            for attempt_no in (1, 2):
                connection.execute(
                    text(
                        "INSERT INTO practice_attempts (user_id, run_id, item_id, item_version, answer,"
                        " outcome, graded_by, answered_at, attempt_no)"
                        " VALUES (:user, :run, 'B1-T-01-P01', 1, 'was', 'wrong', 'rule', now(), :no)"
                    ),
                    {"user": user_id, "run": run_id, "no": attempt_no},
                )

        downgrade_past(config, SET_RUNS)

        with scratch.connect() as connection:
            kinds = list(connection.scalars(text("SELECT kind FROM practice_runs")))
            attempts = connection.scalar(text("SELECT count(*) FROM practice_attempts"))
        assert (kinds, attempts) == (["unit"], 1)
        command.upgrade(config, "head")
    finally:
        scratch.dispose()


def test_m4_l7_downgrade_keeps_paused_cards_as_active_ones(scratch_url: str) -> None:
    config = alembic_config(scratch_url)
    scratch = create_engine(scratch_url)
    try:
        command.upgrade(config, "head")
        with scratch.begin() as connection:
            one_row_per_checked_table(connection)
            connection.execute(text("UPDATE srs_cards SET suspended_at = now(), lapses = 6, reps = 7"))

        downgrade_past(config, SUSPENDED_AT)

        with scratch.connect() as connection:
            cards = connection.execute(text("SELECT item_id, lapses, reps FROM srs_cards")).all()
        assert [tuple(card) for card in cards] == [("W1", 6, 7)]
        command.upgrade(config, "head")
    finally:
        scratch.dispose()


def test_m4_habit_revisions_go_down_and_up_with_quick_sessions_and_address_attempts(scratch_url: str) -> None:
    config = alembic_config(scratch_url)
    scratch = create_engine(scratch_url)
    try:
        command.upgrade(config, "head")
        with scratch.begin() as connection:
            one_row_per_checked_table(connection)
            user_id = connection.scalar(text("SELECT id FROM users"))
            connection.execute(
                text(
                    "INSERT INTO study_sessions (user_id, study_day, minutes, steps, started_at, kind,"
                    " status) VALUES (:user, current_date - 1, 10, '[]', now(), 'quick', 'finished')"
                ),
                {"user": user_id},
            )
            connection.execute(
                text(
                    "INSERT INTO study_reminders (user_id, study_day, sent_at)"
                    " VALUES (:user, current_date, now())"
                ),
                {"user": user_id},
            )
            connection.execute(
                text(
                    "INSERT INTO auth_attempts (email_hash, ip_hash)"
                    " VALUES (NULL, '\\x01'), ('\\x02', '\\x03')"
                )
            )

        downgrade_past(config, HABIT)

        with scratch.connect() as connection:
            attempts = connection.scalar(text("SELECT count(*) FROM auth_attempts"))
            sessions = connection.scalar(text("SELECT count(*) FROM study_sessions"))
        assert (attempts, sessions) == (1, 2)
        assert "study_reminders" not in public_tables(scratch)
        command.upgrade(config, "head")
        with scratch.connect() as connection:
            kinds = list(connection.scalars(text("SELECT kind FROM study_sessions ORDER BY kind")))
        assert kinds == ["full", "full"]
    finally:
        scratch.dispose()
