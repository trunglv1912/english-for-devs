"""study sessions"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b659850d400a"
down_revision: str | None = "dbfbd22f16f8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "study_sessions",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("study_day", sa.Date(), nullable=False),
        sa.Column("minutes", sa.SmallInteger(), nullable=False),
        sa.Column("status", sa.String(length=12), server_default="active", nullable=False),
        sa.Column("steps", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "status IN ('active', 'finished', 'expired', 'discarded')", name=op.f("ck_study_sessions_status")
        ),
        sa.CheckConstraint("minutes IN (10, 20)", name=op.f("ck_study_sessions_minutes")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_study_sessions_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_study_sessions")),
    )
    op.create_index(
        op.f("ix_study_sessions_user_id"),
        "study_sessions",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_index(
        op.f("ix_study_sessions_user_id_study_day"), "study_sessions", ["user_id", "study_day"], unique=False
    )
    op.execute("ALTER TABLE study_sessions ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_index(op.f("ix_study_sessions_user_id_study_day"), table_name="study_sessions")
    op.drop_index(
        op.f("ix_study_sessions_user_id"),
        table_name="study_sessions",
        postgresql_where=sa.text("status = 'active'"),
    )
    op.drop_table("study_sessions")
