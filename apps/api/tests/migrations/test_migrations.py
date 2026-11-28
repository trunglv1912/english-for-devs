import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, make_url, text

from app.models import metadata
from tests.support import TEST_DATABASE_URL, alembic_config, public_tables

FILE_NAME = re.compile(r"^\d{8}_\d{4}_[a-z0-9_]+\.py$")
NAME_PREFIXES = ("pk_", "uq_", "ix_", "fk_", "ck_")
SCRATCH_DB = "efd_migrations_test"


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
