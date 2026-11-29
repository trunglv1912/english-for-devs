"""habit kind and reminders"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e4a7c2b9d1f6"
down_revision: str | None = "b3d5a8e1c7f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "study_sessions", sa.Column("kind", sa.String(length=8), server_default="full", nullable=False)
    )
    op.create_check_constraint(op.f("ck_study_sessions_kind"), "study_sessions", "kind IN ('full', 'quick')")
    op.create_table(
        "study_reminders",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("study_day", sa.Date(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_study_reminders_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_study_reminders")),
    )
    op.execute("ALTER TABLE study_reminders ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("study_reminders")
    op.drop_constraint(op.f("ck_study_sessions_kind"), "study_sessions", type_="check")
    op.drop_column("study_sessions", "kind")
