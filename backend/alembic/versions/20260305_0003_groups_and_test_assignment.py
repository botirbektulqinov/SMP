"""add groups and test group assignment"""

from alembic import op
import sqlalchemy as sa

revision = "20260305_0003"
down_revision = "20260304_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "groups",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("class_weekday", sa.Integer(), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False, server_default="Asia/Karachi"),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_groups_id", "groups", ["id"], unique=False)
    op.create_index("ix_groups_creator_id", "groups", ["creator_id"], unique=False)

    op.add_column("tests", sa.Column("group_id", sa.Integer(), nullable=True))
    op.create_index("ix_tests_group_id", "tests", ["group_id"], unique=False)
    op.create_foreign_key(
        "fk_tests_group_id_groups",
        "tests",
        "groups",
        ["group_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_tests_group_id_groups", "tests", type_="foreignkey")
    op.drop_index("ix_tests_group_id", table_name="tests")
    op.drop_column("tests", "group_id")

    op.drop_index("ix_groups_creator_id", table_name="groups")
    op.drop_index("ix_groups_id", table_name="groups")
    op.drop_table("groups")
