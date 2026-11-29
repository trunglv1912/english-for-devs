"""srs cards and reviews"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "06a794f485a7"
down_revision: str | None = "b659850d400a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "srs_cards",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("item_kind", sa.String(length=16), nullable=False),
        sa.Column("item_id", sa.Text(), nullable=False),
        sa.Column("introduced_on", sa.Date(), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("state", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("step", sa.SmallInteger(), nullable=True),
        sa.Column("stability", sa.Double(), nullable=True),
        sa.Column("difficulty", sa.Double(), nullable=True),
        sa.Column("last_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reps", sa.Integer(), server_default="0", nullable=False),
        sa.Column("lapses", sa.Integer(), server_default="0", nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("item_kind IN ('word')", name=op.f("ck_srs_cards_item_kind")),
        sa.CheckConstraint("state BETWEEN 1 AND 3", name=op.f("ck_srs_cards_state")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_srs_cards_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_srs_cards")),
        sa.UniqueConstraint(
            "user_id", "item_kind", "item_id", name=op.f("uq_srs_cards_user_id_item_kind_item_id")
        ),
    )
    op.create_index(op.f("ix_srs_cards_user_id_due_at"), "srs_cards", ["user_id", "due_at"], unique=False)
    op.create_index(
        op.f("ix_srs_cards_user_id_introduced_on"), "srs_cards", ["user_id", "introduced_on"], unique=False
    )
    op.create_table(
        "srs_reviews",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("card_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=True),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("state_before", sa.SmallInteger(), nullable=False),
        sa.Column("due_before", sa.DateTime(timezone=True), nullable=False),
        sa.Column("due_after", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("rating BETWEEN 1 AND 4", name=op.f("ck_srs_reviews_rating")),
        sa.ForeignKeyConstraint(
            ["card_id"], ["srs_cards.id"], name=op.f("fk_srs_reviews_card_id_srs_cards"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["study_sessions.id"],
            name=op.f("fk_srs_reviews_session_id_study_sessions"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_srs_reviews_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_srs_reviews")),
    )
    op.create_index(op.f("ix_srs_reviews_card_id"), "srs_reviews", ["card_id"], unique=False)
    op.create_index(op.f("ix_srs_reviews_session_id"), "srs_reviews", ["session_id"], unique=False)
    op.create_index(
        op.f("ix_srs_reviews_user_id_reviewed_at"), "srs_reviews", ["user_id", "reviewed_at"], unique=False
    )
    for table in ("srs_cards", "srs_reviews"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_index(op.f("ix_srs_reviews_user_id_reviewed_at"), table_name="srs_reviews")
    op.drop_index(op.f("ix_srs_reviews_session_id"), table_name="srs_reviews")
    op.drop_index(op.f("ix_srs_reviews_card_id"), table_name="srs_reviews")
    op.drop_table("srs_reviews")
    op.drop_index(op.f("ix_srs_cards_user_id_introduced_on"), table_name="srs_cards")
    op.drop_index(op.f("ix_srs_cards_user_id_due_at"), table_name="srs_cards")
    op.drop_table("srs_cards")
