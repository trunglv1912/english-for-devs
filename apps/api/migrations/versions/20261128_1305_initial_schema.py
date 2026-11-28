"""initial schema"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "dbfbd22f16f8"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES = (
    "allowlist",
    "auth_attempts",
    "content_packs",
    "email_outbox",
    "login_tokens",
    "users",
    "content_levels",
    "sessions",
    "teachers",
    "user_settings",
    "content_placement_items",
    "content_units",
    "content_words",
    "content_practice_items",
)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")
    op.create_table(
        "allowlist",
        sa.Column("email", postgresql.CITEXT(), nullable=False),
        sa.Column("note", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("email", name=op.f("pk_allowlist")),
    )
    op.create_table(
        "auth_attempts",
        sa.Column("email_hash", sa.LargeBinary(), nullable=False),
        sa.Column("ip_hash", sa.LargeBinary(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auth_attempts")),
    )
    op.create_index(
        op.f("ix_auth_attempts_email_hash_created_at"),
        "auth_attempts",
        ["email_hash", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_auth_attempts_ip_hash_created_at"), "auth_attempts", ["ip_hash", "created_at"], unique=False
    )
    op.create_table(
        "content_packs",
        sa.Column("pack", sa.String(length=40), nullable=False),
        sa.Column("version", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("loaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("manifest", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("pack", name=op.f("pk_content_packs")),
    )
    op.create_table(
        "email_outbox",
        sa.Column("template", sa.String(length=40), nullable=False),
        sa.Column("to_email", postgresql.CITEXT(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("status", sa.String(length=8), server_default="pending", nullable=False),
        sa.Column("attempts", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("send_after", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('pending', 'sent', 'failed')", name=op.f("ck_email_outbox_status")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_email_outbox")),
    )
    op.create_index(
        op.f("ix_email_outbox_send_after"),
        "email_outbox",
        ["send_after"],
        unique=False,
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.create_table(
        "login_tokens",
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("email", postgresql.CITEXT(), nullable=False),
        sa.Column("purpose", sa.String(length=16), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("request_ip_hash", sa.LargeBinary(), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("purpose IN ('sign_in', 'delete_account')", name=op.f("ck_login_tokens_purpose")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_login_tokens")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_login_tokens_token_hash")),
    )
    op.create_index(op.f("ix_login_tokens_expires_at"), "login_tokens", ["expires_at"], unique=False)
    op.create_table(
        "users",
        sa.Column("email", postgresql.CITEXT(), nullable=False),
        sa.Column("consent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consent_version", sa.String(length=20), nullable=False),
        sa.Column("onboarding_step", sa.SmallInteger(), server_default="1", nullable=False),
        sa.Column("onboarded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deletion_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deletion_due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deletion_reminded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("onboarding_step BETWEEN 1 AND 3", name=op.f("ck_users_onboarding_step")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_index(
        op.f("ix_users_deletion_due_at"),
        "users",
        ["deletion_due_at"],
        unique=False,
        postgresql_where=sa.text("deletion_due_at IS NOT NULL"),
    )
    op.create_table(
        "content_levels",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("order", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("body", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("pack", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'approved', 'needs_changes', 'retired')",
            name=op.f("ck_content_levels_status"),
        ),
        sa.ForeignKeyConstraint(
            ["pack"],
            ["content_packs.pack"],
            name=op.f("fk_content_levels_pack_content_packs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_levels")),
    )
    op.create_table(
        "sessions",
        sa.Column("token_hash", sa.LargeBinary(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_agent", sa.String(length=200), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_sessions_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessions")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_sessions_token_hash")),
    )
    op.create_index(op.f("ix_sessions_user_id"), "sessions", ["user_id"], unique=False)
    op.create_table(
        "teachers",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("email", postgresql.CITEXT(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_teachers_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_teachers")),
        sa.UniqueConstraint("user_id", "email", name=op.f("uq_teachers_user_id_email")),
    )
    op.create_table(
        "user_settings",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("explanation_lang", sa.String(length=8), server_default="vi", nullable=False),
        sa.Column("industry", sa.String(length=32), server_default="software", nullable=False),
        sa.Column("role", sa.String(length=32), server_default="software_engineer", nullable=False),
        sa.Column("role_other", sa.String(length=80), nullable=True),
        sa.Column("goal", sa.String(length=32), server_default="clients", nullable=False),
        sa.Column("session_minutes", sa.SmallInteger(), server_default="10", nullable=False),
        sa.Column("reminder_time", sa.String(length=5), server_default="21:00", nullable=True),
        sa.Column("new_phrases_per_day", sa.SmallInteger(), server_default="10", nullable=False),
        sa.Column("appearance", sa.String(length=8), server_default="system", nullable=False),
        sa.Column("keep_original", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("timezone", sa.String(length=64), server_default="Asia/Ho_Chi_Minh", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "appearance IN ('system', 'light', 'dark')", name=op.f("ck_user_settings_appearance")
        ),
        sa.CheckConstraint(
            "explanation_lang IN ('vi', 'en')", name=op.f("ck_user_settings_explanation_lang")
        ),
        sa.CheckConstraint(
            "goal IN ('clients', 'team_messages', 'meetings', 'career')", name=op.f("ck_user_settings_goal")
        ),
        sa.CheckConstraint("industry IN ('software')", name=op.f("ck_user_settings_industry")),
        sa.CheckConstraint(
            "reminder_time IN ('20:30', '21:00', '21:30')", name=op.f("ck_user_settings_reminder_time")
        ),
        sa.CheckConstraint(
            "role IN ('software_engineer', 'qa_engineer', 'tech_lead', 'pm_ba', 'other')",
            name=op.f("ck_user_settings_role"),
        ),
        sa.CheckConstraint(
            "new_phrases_per_day IN (5, 10, 20)", name=op.f("ck_user_settings_new_phrases_per_day")
        ),
        sa.CheckConstraint("session_minutes IN (10, 20)", name=op.f("ck_user_settings_session_minutes")),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_user_settings_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_user_settings")),
    )
    op.create_table(
        "content_placement_items",
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("level", sa.Text(), nullable=False),
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("order", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("body", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("pack", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'approved', 'needs_changes', 'retired')",
            name=op.f("ck_content_placement_items_status"),
        ),
        sa.ForeignKeyConstraint(
            ["level"],
            ["content_levels.id"],
            name=op.f("fk_content_placement_items_level_content_levels"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["pack"],
            ["content_packs.pack"],
            name=op.f("fk_content_placement_items_pack_content_packs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_placement_items")),
    )
    op.create_index(
        op.f("ix_content_placement_items_pack_level"),
        "content_placement_items",
        ["pack", "level"],
        unique=False,
    )
    op.create_table(
        "content_units",
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("level", sa.Text(), nullable=False),
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("order", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("body", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("pack", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'approved', 'needs_changes', 'retired')",
            name=op.f("ck_content_units_status"),
        ),
        sa.ForeignKeyConstraint(
            ["level"],
            ["content_levels.id"],
            name=op.f("fk_content_units_level_content_levels"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["pack"],
            ["content_packs.pack"],
            name=op.f("fk_content_units_pack_content_packs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_units")),
    )
    op.create_index(op.f("ix_content_units_pack_level"), "content_units", ["pack", "level"], unique=False)
    op.create_table(
        "content_words",
        sa.Column("topic", sa.String(length=80), nullable=False),
        sa.Column("level", sa.Text(), nullable=False),
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("order", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("body", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("pack", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'approved', 'needs_changes', 'retired')",
            name=op.f("ck_content_words_status"),
        ),
        sa.ForeignKeyConstraint(
            ["level"],
            ["content_levels.id"],
            name=op.f("fk_content_words_level_content_levels"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["pack"],
            ["content_packs.pack"],
            name=op.f("fk_content_words_pack_content_packs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_words")),
    )
    op.create_index(op.f("ix_content_words_pack_level"), "content_words", ["pack", "level"], unique=False)
    op.create_table(
        "content_practice_items",
        sa.Column("unit_id", sa.Text(), nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("level", sa.Text(), nullable=False),
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("order", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("body", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("pack", sa.String(length=40), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'approved', 'needs_changes', 'retired')",
            name=op.f("ck_content_practice_items_status"),
        ),
        sa.ForeignKeyConstraint(
            ["level"],
            ["content_levels.id"],
            name=op.f("fk_content_practice_items_level_content_levels"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["pack"],
            ["content_packs.pack"],
            name=op.f("fk_content_practice_items_pack_content_packs"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["unit_id"],
            ["content_units.id"],
            name=op.f("fk_content_practice_items_unit_id_content_units"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_practice_items")),
    )
    op.create_index(
        op.f("ix_content_practice_items_pack_level"),
        "content_practice_items",
        ["pack", "level"],
        unique=False,
    )
    op.create_index(
        op.f("ix_content_practice_items_unit_id"), "content_practice_items", ["unit_id"], unique=False
    )
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_index(op.f("ix_content_practice_items_unit_id"), table_name="content_practice_items")
    op.drop_index(op.f("ix_content_practice_items_pack_level"), table_name="content_practice_items")
    op.drop_table("content_practice_items")
    op.drop_index(op.f("ix_content_words_pack_level"), table_name="content_words")
    op.drop_table("content_words")
    op.drop_index(op.f("ix_content_units_pack_level"), table_name="content_units")
    op.drop_table("content_units")
    op.drop_index(op.f("ix_content_placement_items_pack_level"), table_name="content_placement_items")
    op.drop_table("content_placement_items")
    op.drop_table("user_settings")
    op.drop_table("teachers")
    op.drop_index(op.f("ix_sessions_user_id"), table_name="sessions")
    op.drop_table("sessions")
    op.drop_table("content_levels")
    op.drop_index(
        op.f("ix_users_deletion_due_at"),
        table_name="users",
        postgresql_where=sa.text("deletion_due_at IS NOT NULL"),
    )
    op.drop_table("users")
    op.drop_index(op.f("ix_login_tokens_expires_at"), table_name="login_tokens")
    op.drop_table("login_tokens")
    op.drop_index(
        op.f("ix_email_outbox_send_after"),
        table_name="email_outbox",
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.drop_table("email_outbox")
    op.drop_table("content_packs")
    op.drop_index(op.f("ix_auth_attempts_ip_hash_created_at"), table_name="auth_attempts")
    op.drop_index(op.f("ix_auth_attempts_email_hash_created_at"), table_name="auth_attempts")
    op.drop_table("auth_attempts")
    op.drop_table("allowlist")
