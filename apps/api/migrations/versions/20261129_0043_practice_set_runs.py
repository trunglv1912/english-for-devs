"""practice set runs

Downgrade deletes every set run (their attempts go by cascade) before it restores the unit-only checks
and the one-attempt-per-item key.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b3d5a8e1c7f2"
down_revision: str | None = "5c1e0f7a9d24"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_practice_runs_kind"), "practice_runs", type_="check")
    op.drop_constraint(op.f("ck_practice_runs_status"), "practice_runs", type_="check")
    op.create_check_constraint(op.f("ck_practice_runs_kind"), "practice_runs", "kind IN ('unit', 'set')")
    op.create_check_constraint(
        op.f("ck_practice_runs_status"), "practice_runs", "status IN ('active', 'passed', 'failed', 'done')"
    )
    op.create_check_constraint(
        op.f("ck_practice_runs_kind_status"),
        "practice_runs",
        "(kind = 'unit' AND status <> 'done') OR (kind = 'set' AND status IN ('active', 'done'))",
    )
    op.add_column(
        "practice_attempts", sa.Column("attempt_no", sa.SmallInteger(), server_default="1", nullable=False)
    )
    op.create_check_constraint(
        op.f("ck_practice_attempts_attempt_no"), "practice_attempts", "attempt_no IN (1, 2)"
    )
    op.drop_constraint(op.f("uq_practice_attempts_run_id_item_id"), "practice_attempts", type_="unique")
    op.create_unique_constraint(
        op.f("uq_practice_attempts_run_id_item_id_attempt_no"),
        "practice_attempts",
        ["run_id", "item_id", "attempt_no"],
    )


def downgrade() -> None:
    op.execute("DELETE FROM practice_runs WHERE kind = 'set'")
    op.drop_constraint(
        op.f("uq_practice_attempts_run_id_item_id_attempt_no"), "practice_attempts", type_="unique"
    )
    op.create_unique_constraint(
        op.f("uq_practice_attempts_run_id_item_id"), "practice_attempts", ["run_id", "item_id"]
    )
    op.drop_constraint(op.f("ck_practice_attempts_attempt_no"), "practice_attempts", type_="check")
    op.drop_column("practice_attempts", "attempt_no")
    op.drop_constraint(op.f("ck_practice_runs_kind_status"), "practice_runs", type_="check")
    op.drop_constraint(op.f("ck_practice_runs_status"), "practice_runs", type_="check")
    op.drop_constraint(op.f("ck_practice_runs_kind"), "practice_runs", type_="check")
    op.create_check_constraint(op.f("ck_practice_runs_kind"), "practice_runs", "kind IN ('unit')")
    op.create_check_constraint(
        op.f("ck_practice_runs_status"), "practice_runs", "status IN ('active', 'passed', 'failed')"
    )
