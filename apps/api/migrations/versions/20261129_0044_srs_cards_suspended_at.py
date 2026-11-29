"""srs cards suspended at

Downgrade drops the column, so every paused card becomes active again with its FSRS state and lapses.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e4a7c2d9b6f1"
down_revision: str | None = "5c1e0f7a9d24"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("srs_cards", sa.Column("suspended_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("srs_cards", "suspended_at")
