"""add answers json to results"""

from alembic import op
import sqlalchemy as sa

revision = "20260304_0002"
down_revision = "20260302_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "results",
        sa.Column("answers_json", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
    )
    op.alter_column("results", "answers_json", server_default=None)


def downgrade() -> None:
    op.drop_column("results", "answers_json")
