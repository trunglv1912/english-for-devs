"""unit progress"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "5c1e0f7a9d24"
down_revision: str | None = "747989c9c75d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "unit_progress",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("unit_id", sa.Text(), nullable=False),
        sa.Column("concept_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("examples_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("use_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_unit_progress_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_unit_progress")),
        sa.UniqueConstraint("user_id", "unit_id", name=op.f("uq_unit_progress_user_id_unit_id")),
    )
    op.execute("ALTER TABLE unit_progress ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("unit_progress")
