from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

ALLOWED_TICKERS: tuple[str, ...] = ("btc_usd", "eth_usd")
TickerName = Literal["btc_usd", "eth_usd"]
MAX_UNIX_TS = 9_223_372_036_854_775_807


@dataclass(frozen=True, slots=True)
class IndexPrice:
    """Index price, полученная от Deribit."""

    index_name: str
    price: Decimal


@dataclass(frozen=True, slots=True)
class PriceTick:
    """Сохранённая котировка: тикер, цена и UNIX-секунды."""

    ticker: str
    price: Decimal
    ts: int
    id: int | None = None
