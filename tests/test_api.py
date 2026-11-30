from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_price_query
from app.domain.models import PriceTick
from app.main import create_app
from app.services.price_query import PriceQuery


class MemoryRepository:
    def __init__(self, ticks: list[PriceTick]) -> None:
        self._ticks = ticks

    def list_by_ticker(self, ticker: str) -> list[PriceTick]:
        return [tick for tick in self._ticks if tick.ticker == ticker]

    def get_latest(self, ticker: str) -> PriceTick | None:
        rows = self.list_by_ticker(ticker)
        if not rows:
            return None
        return rows[0]

    def list_in_range(
        self,
        ticker: str,
        from_ts: int | None,
        to_ts: int | None,
    ) -> list[PriceTick]:
        rows: list[PriceTick] = []
        for tick in self.list_by_ticker(ticker):
            if from_ts is not None and tick.ts < from_ts:
                continue
            if to_ts is not None and tick.ts > to_ts:
                continue
            rows.append(tick)
        return rows


@pytest.fixture
def client() -> TestClient:
    query = PriceQuery(
        MemoryRepository(  # type: ignore[arg-type]
            [
                PriceTick(ticker="btc_usd", price=Decimal("100.5"), ts=200),
                PriceTick(ticker="btc_usd", price=Decimal("90"), ts=100),
            ]
        )
    )
    app = create_app()
    app.dependency_overrides[get_price_query] = lambda: query
    return TestClient(app)


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/prices", "/prices/latest", "/prices/history"])
def test_ticker_is_required(client: TestClient, path: str) -> None:
    response = client.get(path)
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


@pytest.mark.parametrize("path", ["/prices", "/prices/latest", "/prices/history"])
def test_unknown_ticker_is_rejected(client: TestClient, path: str) -> None:
    response = client.get(path, params={"ticker": "doge_usd"})
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_list_prices(client: TestClient) -> None:
    response = client.get("/prices", params={"ticker": "btc_usd"})
    assert response.status_code == 200
    assert response.json() == [
        {"ticker": "btc_usd", "price": "100.5", "ts": 200},
        {"ticker": "btc_usd", "price": "90", "ts": 100},
    ]


def test_latest_price(client: TestClient) -> None:
    response = client.get("/prices/latest", params={"ticker": "btc_usd"})
    assert response.status_code == 200
    assert response.json() == {"ticker": "btc_usd", "price": "100.5", "ts": 200}


def test_latest_without_rows(client: TestClient) -> None:
    response = client.get("/prices/latest", params={"ticker": "eth_usd"})
    assert response.status_code == 404
    assert response.json() == {
        "code": "not_found",
        "message": "Нет сохранённой цены для этого тикера",
    }


def test_history_is_inclusive(client: TestClient) -> None:
    response = client.get(
        "/prices/history",
        params={"ticker": "btc_usd", "from": 100, "to": 100},
    )
    assert response.status_code == 200
    assert response.json() == [{"ticker": "btc_usd", "price": "90", "ts": 100}]


def test_history_from_only(client: TestClient) -> None:
    response = client.get("/prices/history", params={"ticker": "btc_usd", "from": 200})
    assert response.status_code == 200
    assert [row["ts"] for row in response.json()] == [200]


def test_history_requires_a_bound(client: TestClient) -> None:
    response = client.get("/prices/history", params={"ticker": "btc_usd"})
    assert response.status_code == 422
    assert response.json()["message"] == "Нужна хотя бы одна граница: from или to"


def test_history_timestamp_is_bounded(client: TestClient) -> None:
    response = client.get(
        "/prices/history",
        params={"ticker": "btc_usd", "from": 2**63},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_unexpected_error_does_not_leak_details() -> None:
    app = create_app()

    def explode() -> PriceQuery:
        raise RuntimeError("postgresql://prices:secret@postgres/prices")

    app.dependency_overrides[get_price_query] = explode
    response = TestClient(app, raise_server_exceptions=False).get(
        "/prices",
        params={"ticker": "btc_usd"},
    )
    assert response.status_code == 500
    assert response.json() == {
        "code": "internal_error",
        "message": "Внутренняя ошибка",
    }
    assert "secret" not in response.text


def test_history_rejects_inverted_range(client: TestClient) -> None:
    response = client.get(
        "/prices/history",
        params={"ticker": "btc_usd", "from": 10, "to": 1},
    )
    assert response.status_code == 422
    assert response.json()["message"] == "Параметр from больше to"
