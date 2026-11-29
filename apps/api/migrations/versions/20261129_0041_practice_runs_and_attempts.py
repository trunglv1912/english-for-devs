"""practice runs and attempts"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "747989c9c75d"
down_revision: str | None = "06a794f485a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "practice_runs",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=8), nullable=False),
        sa.Column("ref", sa.Text(), nullable=False),
        sa.Column("item_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=8), server_default="active", nullable=False),
        sa.Column("right_count", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("kind IN ('unit')", name=op.f("ck_practice_runs_kind")),
        sa.CheckConstraint("status IN ('active', 'passed', 'failed')", name=op.f("ck_practice_runs_status")),
        sa.CheckConstraint("right_count >= 0", name=op.f("ck_practice_runs_right_count")),
        sa.CheckConstraint(
            "(status = 'active') = (finished_at IS NULL)", name=op.f("ck_practice_runs_finished_at")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_practice_runs_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_practice_runs")),
    )
    op.create_index(
        op.f("ix_practice_runs_user_id_kind_ref"),
        "practice_runs",
        ["user_id", "kind", "ref"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        op.f("ix_practice_runs_user_id_kind_ref_status"),
        "practice_runs",
        ["user_id", "kind", "ref", "status"],
        unique=False,
    )
    op.create_table(
        "practice_attempts",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Text(), nullable=False),
        sa.Column("item_version", sa.Integer(), nullable=False),
        sa.Column("answer", sa.String(length=300), nullable=False),
        sa.Column("outcome", sa.String(length=8), nullable=False),
        sa.Column("graded_by", sa.String(length=4), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("graded_by IN ('rule', 'self')", name=op.f("ck_practice_attempts_graded_by")),
        sa.CheckConstraint(
            "outcome IN ('right', 'also', 'wrong', 'check')", name=op.f("ck_practice_attempts_outcome")
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["practice_runs.id"],
            name=op.f("fk_practice_attempts_run_id_practice_runs"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_practice_attempts_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_practice_attempts")),
        sa.UniqueConstraint("run_id", "item_id", name=op.f("uq_practice_attempts_run_id_item_id")),
    )
    op.create_index(
        op.f("ix_practice_attempts_user_id_answered_at"),
        "practice_attempts",
        ["user_id", "answered_at"],
        unique=False,
    )
    for table in ("practice_runs", "practice_attempts"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_index(op.f("ix_practice_attempts_user_id_answered_at"), table_name="practice_attempts")
    op.drop_table("practice_attempts")
    op.drop_index(op.f("ix_practice_runs_user_id_kind_ref_status"), table_name="practice_runs")
    op.drop_index(
        op.f("ix_practice_runs_user_id_kind_ref"),
        table_name="practice_runs",
        postgresql_where=sa.text("status = 'active'"),
    )
    op.drop_table("practice_runs")
