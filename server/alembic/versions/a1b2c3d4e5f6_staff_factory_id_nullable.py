"""staff factory_id nullable for super_admin

Revision ID: a1b2c3d4e5f6
Revises: 7bec6d5dd4af
Create Date: 2026-04-19
"""
from alembic import op
import sqlalchemy as sa

revision = "a1b2c3d4e5f6"
down_revision = "7bec6d5dd4af"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("staff", "factory_id", existing_type=sa.BigInteger(), nullable=True)


def downgrade() -> None:
    op.alter_column("staff", "factory_id", existing_type=sa.BigInteger(), nullable=False)
