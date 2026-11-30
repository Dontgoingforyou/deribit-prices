from decimal import Decimal

from sqlalchemy import BigInteger, Index, Numeric, String, desc
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.base import Base


class PriceTickRow(Base):
    __tablename__ = "price_ticks"
    __table_args__ = (Index("ix_price_ticks_ticker_ts", "ticker", desc("ts")),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(String(32), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    ts: Mapped[int] = mapped_column(BigInteger, nullable=False)
