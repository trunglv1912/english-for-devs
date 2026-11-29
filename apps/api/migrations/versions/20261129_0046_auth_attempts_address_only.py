"""auth attempts by address only

A failed reminder-link attempt is counted against the address alone, so its row has no email hash.
Downgrade deletes those rows before it restores NOT NULL.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "9f2b6d4e8a13"
down_revision: str | None = "e4a7c2b9d1f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.alter_column("auth_attempts", "email_hash", nullable=True)


def downgrade() -> None:
    op.execute("DELETE FROM auth_attempts WHERE email_hash IS NULL")
    op.alter_column("auth_attempts", "email_hash", nullable=False)
