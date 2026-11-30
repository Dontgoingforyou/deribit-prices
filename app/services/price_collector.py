import logging
import time
from collections.abc import Callable

from app.domain.exceptions import DeribitError
from app.domain.models import PriceTick
from app.infrastructure.db.repository import PriceRepository
from app.infrastructure.deribit.client import DeribitClient

logger = logging.getLogger(__name__)


class PriceCollector:
    """Скачивает index price и пишет точку по каждому тикеру отдельно."""

    def __init__(
        self,
        client: DeribitClient,
        repository: PriceRepository,
        tickers: tuple[str, ...],
        clock: Callable[[], int] | None = None,
    ) -> None:
        self._client = client
        self._repository = repository
        self._tickers = tickers
        self._clock = clock or (lambda: int(time.time()))

    async def collect(self) -> None:
        """Сохраняет успешные тикеры. Если не записан ни один, поднимает DeribitError."""

        saved = 0
        async with self._client:
            for ticker in self._tickers:
                if await self._save_ticker(ticker):
                    saved += 1
        if saved == 0 and self._tickers:
            raise DeribitError("Не удалось получить ни одной котировки")

    async def _save_ticker(self, ticker: str) -> bool:
        try:
            quote = await self._client.get_index_price(ticker)
        except DeribitError as exc:
            logger.warning("Биржа не отдала котировку %s: %s", ticker, exc.message)
            return False
        recorded_at = self._clock()
        self._repository.add(PriceTick(ticker=ticker, price=quote.price, ts=recorded_at))
        self._repository.commit()
        logger.info("Сохранена котировка %s на %s", ticker, recorded_at)
        return True
