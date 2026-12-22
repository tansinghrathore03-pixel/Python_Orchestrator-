"""Add processes and scheduled trigger timezone."""

from alembic import op
import sqlalchemy as sa


revision = "rev_processes_timezone"
down_revision = "4f2c8a9d1b73"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "Processes",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=True),
        sa.Column("process_args", sa.String(length=1000), nullable=True),
        sa.Column("process_path", sa.String(length=250), nullable=False),
        sa.Column("is_git_repo", sa.Boolean(), nullable=False),
        sa.Column("git_branch", sa.String(length=100), nullable=True),
        sa.Column("is_blocking", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("name"),
    )
    op.add_column("Scheduled_Triggers", sa.Column("timezone", sa.String(length=100), nullable=True))
    op.execute("UPDATE Scheduled_Triggers SET timezone = 'UTC' WHERE timezone IS NULL")


def downgrade() -> None:
    op.drop_column("Scheduled_Triggers", "timezone")
    op.drop_table("Processes")
