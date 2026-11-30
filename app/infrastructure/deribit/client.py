import json
from decimal import Decimal, InvalidOperation
from typing import Protocol
from urllib.parse import urlparse

import aiohttp

from app.domain.exceptions import DeribitError
from app.domain.models import IndexPrice

_ALLOWED_HOSTS = frozenset({"www.deribit.com", "test.deribit.com"})
_MAX_BODY_BYTES = 65_536


class HttpTransport(Protocol):
    async def __aenter__(self) -> "HttpTransport": ...

    async def __aexit__(self, exc_type: object, exc: object, traceback: object) -> None: ...

    async def get_text(self, url: str, params: dict[str, str]) -> tuple[int, str]: ...


class AiohttpTransport:
    """HTTP через aiohttp. Прокси из окружения и редиректы не используются."""

    def __init__(self, timeout_seconds: float) -> None:
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self._session: aiohttp.ClientSession | None = None

    async def __aenter__(self) -> "AiohttpTransport":
        self._session = aiohttp.ClientSession(timeout=self._timeout, trust_env=False)
        return self

    async def __aexit__(self, exc_type: object, exc: object, traceback: object) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    async def get_text(self, url: str, params: dict[str, str]) -> tuple[int, str]:
        session = self._session
        if session is None:
            raise DeribitError("Клиент биржи не открыт")
        try:
            async with session.get(url, params=params, allow_redirects=False) as response:
                body = await response.content.read(_MAX_BODY_BYTES + 1)
                if len(body) > _MAX_BODY_BYTES:
                    raise DeribitError("Биржа вернула слишком большой ответ")
                return response.status, body.decode("utf-8", errors="replace")
        except (aiohttp.ClientError, TimeoutError) as exc:
            raise DeribitError("Биржа не ответила") from exc


class DeribitClient:
    """Клиент public/get_index_price. Хост только из разрешённого списка."""

    def __init__(
        self,
        base_url: str,
        timeout_seconds: float,
        transport: HttpTransport | None = None,
    ) -> None:
        self._base_url = _allowed_base_url(base_url)
        self._transport = transport or AiohttpTransport(timeout_seconds)

    async def __aenter__(self) -> "DeribitClient":
        await self._transport.__aenter__()
        return self

    async def __aexit__(self, exc_type: object, exc: object, traceback: object) -> None:
        await self._transport.__aexit__(exc_type, exc, traceback)

    async def get_index_price(self, index_name: str) -> IndexPrice:
        """Текущая index price. Сбой биржи поднимает DeribitError."""

        status, body = await self._transport.get_text(
            f"{self._base_url}/public/get_index_price",
            {"index_name": index_name},
        )
        return _parse_index_price(index_name, status, body)


def _parse_index_price(index_name: str, status: int, body: str) -> IndexPrice:
    if status != 200:
        raise DeribitError("Биржа вернула ошибку")
    try:
        payload = json.loads(body, parse_float=Decimal)
    except json.JSONDecodeError as exc:
        raise DeribitError("Биржа вернула не JSON") from exc
    if not isinstance(payload, dict) or payload.get("error") is not None:
        raise DeribitError("Биржа отклонила запрос")
    result = payload.get("result")
    if not isinstance(result, dict) or "index_price" not in result:
        raise DeribitError("В ответе биржи нет цены")
    price = _as_decimal(result["index_price"])
    if price <= 0:
        raise DeribitError("Цена биржи не положительная")
    return IndexPrice(index_name=index_name, price=price)


def _allowed_base_url(base_url: str) -> str:
    parsed = urlparse(base_url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in _ALLOWED_HOSTS
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise DeribitError("Адрес биржи не из разрешённого списка")
    path = parsed.path.rstrip("/")
    return f"https://{parsed.hostname}{path}"


def _as_decimal(value: object) -> Decimal:
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise DeribitError("Цена биржи не число") from exc
