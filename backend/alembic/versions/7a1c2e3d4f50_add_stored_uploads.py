"""add stored_uploads for database-backed document storage

Revision ID: 7a1c2e3d4f50
Revises: d6e7f8a9b0c1
Create Date: 2026-12-18 00:00:00.000000

Hosts without a persistent disk (e.g. free web services) can set
``DOCUMENT_STORAGE=database`` to keep the encrypted upload envelopes in
Postgres instead of ``<data_dir>/uploads``.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7a1c2e3d4f50"
down_revision: Union[str, None] = "d6e7f8a9b0c1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "stored_uploads",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("envelope", sa.LargeBinary(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("stored_uploads")
