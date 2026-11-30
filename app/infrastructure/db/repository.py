from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import PriceTick
from app.infrastructure.db.models import PriceTickRow


class PriceRepository:
    """Единственное место с SQL по таблице price_ticks."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, tick: PriceTick) -> None:
        self._session.add(PriceTickRow(ticker=tick.ticker, price=tick.price, ts=tick.ts))

    def commit(self) -> None:
        self._session.commit()

    def list_by_ticker(self, ticker: str) -> list[PriceTick]:
        statement = (
            select(PriceTickRow)
            .where(PriceTickRow.ticker == ticker)
            .order_by(PriceTickRow.ts.desc(), PriceTickRow.id.desc())
        )
        return [_to_domain(row) for row in self._session.scalars(statement)]

    def get_latest(self, ticker: str) -> PriceTick | None:
        statement = (
            select(PriceTickRow)
            .where(PriceTickRow.ticker == ticker)
            .order_by(PriceTickRow.ts.desc(), PriceTickRow.id.desc())
            .limit(1)
        )
        row = self._session.scalar(statement)
        if row is None:
            return None
        return _to_domain(row)

    def list_in_range(
        self,
        ticker: str,
        from_ts: int | None,
        to_ts: int | None,
    ) -> list[PriceTick]:
        statement = select(PriceTickRow).where(PriceTickRow.ticker == ticker)
        if from_ts is not None:
            statement = statement.where(PriceTickRow.ts >= from_ts)
        if to_ts is not None:
            statement = statement.where(PriceTickRow.ts <= to_ts)
        statement = statement.order_by(PriceTickRow.ts.desc(), PriceTickRow.id.desc())
        return [_to_domain(row) for row in self._session.scalars(statement)]


def _to_domain(row: PriceTickRow) -> PriceTick:
    return PriceTick(id=row.id, ticker=row.ticker, price=row.price, ts=row.ts)
