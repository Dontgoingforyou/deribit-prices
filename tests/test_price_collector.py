from decimal import Decimal

import pytest

from app.domain.exceptions import DeribitError
from app.domain.models import IndexPrice, PriceTick
from app.services.price_collector import PriceCollector


class FakeDeribitClient:
    def __init__(self, failed: set[str] | None = None) -> None:
        self._failed = failed or set()

    async def __aenter__(self) -> "FakeDeribitClient":
        return self

    async def __aexit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None

    async def get_index_price(self, index_name: str) -> IndexPrice:
        if index_name in self._failed:
            raise DeribitError("биржа недоступна")
        return IndexPrice(index_name=index_name, price=Decimal("10"))


class FakeRepository:
    def __init__(self) -> None:
        self.ticks: list[PriceTick] = []
        self.commits = 0

    def add(self, tick: PriceTick) -> None:
        self.ticks.append(tick)

    def commit(self) -> None:
        self.commits += 1


@pytest.mark.asyncio
async def test_saves_both_tickers() -> None:
    repository = FakeRepository()
    collector = PriceCollector(
        FakeDeribitClient(),
        repository,  # type: ignore[arg-type]
        ("btc_usd", "eth_usd"),
        clock=lambda: 1_700_000_000,
    )

    await collector.collect()

    assert [(tick.ticker, tick.price, tick.ts) for tick in repository.ticks] == [
        ("btc_usd", Decimal("10"), 1_700_000_000),
        ("eth_usd", Decimal("10"), 1_700_000_000),
    ]
    assert repository.commits == 2


@pytest.mark.asyncio
async def test_one_ticker_failure_does_not_cancel_the_other() -> None:
    repository = FakeRepository()
    collector = PriceCollector(
        FakeDeribitClient({"eth_usd"}),
        repository,  # type: ignore[arg-type]
        ("btc_usd", "eth_usd"),
        clock=lambda: 10,
    )

    await collector.collect()

    assert [tick.ticker for tick in repository.ticks] == ["btc_usd"]
    assert repository.commits == 1


@pytest.mark.asyncio
async def test_total_failure_is_raised() -> None:
    collector = PriceCollector(
        FakeDeribitClient({"btc_usd", "eth_usd"}),
        FakeRepository(),  # type: ignore[arg-type]
        ("btc_usd", "eth_usd"),
    )

    with pytest.raises(DeribitError, match="ни одной"):
        await collector.collect()
