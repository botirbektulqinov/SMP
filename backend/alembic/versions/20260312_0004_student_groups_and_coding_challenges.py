"""add student groups to results and coding challenges"""

from alembic import op
import sqlalchemy as sa

revision = "20260312_0004"
down_revision = "20260305_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("results", sa.Column("student_group_id", sa.Integer(), nullable=True))
    op.create_index("ix_results_student_group_id", "results", ["student_group_id"], unique=False)
    op.create_foreign_key(
        "fk_results_student_group_id_groups",
        "results",
        "groups",
        ["student_group_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "coding_challenges",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("function_name", sa.String(length=120), nullable=False),
        sa.Column("starter_code", sa.Text(), nullable=False),
        sa.Column("language", sa.String(length=32), nullable=False, server_default="python"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("active_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("active_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("link_uuid", sa.String(length=36), nullable=False),
        sa.Column("test_cases_json", sa.JSON(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("group_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["group_id"], ["groups.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("link_uuid"),
    )
    op.create_index("ix_coding_challenges_id", "coding_challenges", ["id"], unique=False)
    op.create_index("ix_coding_challenges_link_uuid", "coding_challenges", ["link_uuid"], unique=False)
    op.create_index("ix_coding_challenges_creator_id", "coding_challenges", ["creator_id"], unique=False)
    op.create_index("ix_coding_challenges_group_id", "coding_challenges", ["group_id"], unique=False)

    op.create_table(
        "coding_submissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("student_group_id", sa.Integer(), nullable=True),
        sa.Column("student_name", sa.String(length=255), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("passed_count", sa.Integer(), nullable=False),
        sa.Column("total_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("results_json", sa.JSON(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["challenge_id"], ["coding_challenges.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_group_id"], ["groups.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_coding_submissions_id", "coding_submissions", ["id"], unique=False)
    op.create_index("ix_coding_submissions_challenge_id", "coding_submissions", ["challenge_id"], unique=False)
    op.create_index("ix_coding_submissions_student_group_id", "coding_submissions", ["student_group_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_coding_submissions_student_group_id", table_name="coding_submissions")
    op.drop_index("ix_coding_submissions_challenge_id", table_name="coding_submissions")
    op.drop_index("ix_coding_submissions_id", table_name="coding_submissions")
    op.drop_table("coding_submissions")

    op.drop_index("ix_coding_challenges_group_id", table_name="coding_challenges")
    op.drop_index("ix_coding_challenges_creator_id", table_name="coding_challenges")
    op.drop_index("ix_coding_challenges_link_uuid", table_name="coding_challenges")
    op.drop_index("ix_coding_challenges_id", table_name="coding_challenges")
    op.drop_table("coding_challenges")

    op.drop_constraint("fk_results_student_group_id_groups", "results", type_="foreignkey")
    op.drop_index("ix_results_student_group_id", table_name="results")
    op.drop_column("results", "student_group_id")

