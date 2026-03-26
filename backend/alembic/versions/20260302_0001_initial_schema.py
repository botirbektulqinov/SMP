"""initial schema"""

from alembic import op
import sqlalchemy as sa

revision = "20260302_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.Enum("teacher", "admin", name="userrole", native_enum=False), nullable=False),
    )
    op.create_index("ix_users_id", "users", ["id"], unique=False)
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "tests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("questions_json", sa.JSON(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("active_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("link_uuid", sa.String(length=36), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_tests_id", "tests", ["id"], unique=False)
    op.create_index("ix_tests_link_uuid", "tests", ["link_uuid"], unique=True)
    op.create_index("ix_tests_creator_id", "tests", ["creator_id"], unique=False)

    op.create_table(
        "results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("test_id", sa.Integer(), nullable=False),
        sa.Column("student_name", sa.String(length=255), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("violations", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["test_id"], ["tests.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_results_id", "results", ["id"], unique=False)
    op.create_index("ix_results_test_id", "results", ["test_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_results_test_id", table_name="results")
    op.drop_index("ix_results_id", table_name="results")
    op.drop_table("results")

    op.drop_index("ix_tests_creator_id", table_name="tests")
    op.drop_index("ix_tests_link_uuid", table_name="tests")
    op.drop_index("ix_tests_id", table_name="tests")
    op.drop_table("tests")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_id", table_name="users")
    op.drop_table("users")
