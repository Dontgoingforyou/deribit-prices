"""create price ticks

Revision ID: b7e1c0a9d2f4
Revises:
Create Date: 2026-11-30

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7e1c0a9d2f4"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "price_ticks",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("ticker", sa.String(length=32), nullable=False),
        sa.Column("price", sa.Numeric(precision=20, scale=8), nullable=False),
        sa.Column("ts", sa.BigInteger(), nullable=False),
    )
    op.execute("CREATE INDEX ix_price_ticks_ticker_ts ON price_ticks (ticker, ts DESC)")


def downgrade() -> None:
    # DROP удаляет сохранённые котировки без восстановления.
    op.drop_index("ix_price_ticks_ticker_ts", table_name="price_ticks")
    op.drop_table("price_ticks")
