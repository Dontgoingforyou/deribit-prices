from decimal import Decimal

import pytest

from app.domain.exceptions import DeribitError
from app.infrastructure.deribit.client import DeribitClient


class FakeTransport:
    def __init__(self, status: int, body: str) -> None:
        self._status = status
        self._body = body
        self.calls: list[tuple[str, dict[str, str]]] = []

    async def __aenter__(self) -> "FakeTransport":
        return self

    async def __aexit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None

    async def get_text(self, url: str, params: dict[str, str]) -> tuple[int, str]:
        self.calls.append((url, params))
        return self._status, self._body


@pytest.mark.asyncio
async def test_reads_index_price() -> None:
    transport = FakeTransport(
        200,
        '{"jsonrpc":"2.0","result":{"index_price":100.5,"estimated_delivery_price":100.5}}',
    )
    client = DeribitClient("https://www.deribit.com/api/v2", 5, transport)

    async with client:
        quote = await client.get_index_price("btc_usd")

    assert quote.index_name == "btc_usd"
    assert quote.price == Decimal("100.5")
    assert transport.calls == [
        (
            "https://www.deribit.com/api/v2/public/get_index_price",
            {"index_name": "btc_usd"},
        )
    ]


@pytest.mark.asyncio
async def test_jsonrpc_error_is_deribit_error() -> None:
    transport = FakeTransport(
        200,
        '{"jsonrpc":"2.0","error":{"code":-32602,"message":"Invalid params"}}',
    )
    client = DeribitClient("https://www.deribit.com/api/v2", 5, transport)

    with pytest.raises(DeribitError, match="отклонила"):
        async with client:
            await client.get_index_price("btc_usd")


def test_base_url_must_be_deribit_https() -> None:
    with pytest.raises(DeribitError, match="разреш"):
        DeribitClient("http://127.0.0.1/api/v2", 5)
    with pytest.raises(DeribitError, match="разреш"):
        DeribitClient("https://example.com/api/v2", 5)
    with pytest.raises(DeribitError, match="разреш"):
        DeribitClient("https://user:secret@www.deribit.com/api/v2", 5)


@pytest.mark.asyncio
async def test_non_positive_price_is_rejected() -> None:
    transport = FakeTransport(
        200,
        '{"jsonrpc":"2.0","result":{"index_price":0,"estimated_delivery_price":0}}',
    )
    client = DeribitClient("https://www.deribit.com/api/v2", 5, transport)

    with pytest.raises(DeribitError, match="положитель"):
        async with client:
            await client.get_index_price("btc_usd")


@pytest.mark.asyncio
async def test_redirect_is_not_followed() -> None:
    transport = FakeTransport(302, "")
    client = DeribitClient("https://test.deribit.com/api/v2", 5, transport)

    with pytest.raises(DeribitError, match="ошибку"):
        async with client:
            await client.get_index_price("btc_usd")


@pytest.mark.asyncio
async def test_http_error_is_deribit_error() -> None:
    transport = FakeTransport(503, "unavailable")
    client = DeribitClient("https://www.deribit.com/api/v2", 5, transport)

    with pytest.raises(DeribitError, match="ошибку"):
        async with client:
            await client.get_index_price("eth_usd")
