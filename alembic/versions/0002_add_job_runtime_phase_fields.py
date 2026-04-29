"""add runtime phase fields to jobs

Revision ID: 0002_add_job_runtime_phase_fields
Revises: 0001_create_jobs_table
Create Date: 2026-04-29 00:40:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0002_add_job_runtime_phase_fields"
down_revision: Union[str, None] = "0001_create_jobs_table"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("jobs", sa.Column("current_phase", sa.String(length=64), nullable=False, server_default="pending"))
    op.add_column("jobs", sa.Column("attempt", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("jobs", sa.Column("phase_started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("jobs", sa.Column("phase_finished_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f("ix_jobs_current_phase"), "jobs", ["current_phase"], unique=False)
    op.alter_column("jobs", "current_phase", server_default=None)
    op.alter_column("jobs", "attempt", server_default=None)


def downgrade() -> None:
    op.drop_index(op.f("ix_jobs_current_phase"), table_name="jobs")
    op.drop_column("jobs", "phase_finished_at")
    op.drop_column("jobs", "phase_started_at")
    op.drop_column("jobs", "attempt")
    op.drop_column("jobs", "current_phase")
