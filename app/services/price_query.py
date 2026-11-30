from app.domain.exceptions import NotFoundError, ValidationError
from app.domain.models import PriceTick
from app.infrastructure.db.repository import PriceRepository


class PriceQuery:
    """Чтение сохранённых котировок для API."""

    def __init__(self, repository: PriceRepository) -> None:
        self._repository = repository

    def list_all(self, ticker: str) -> list[PriceTick]:
        return self._repository.list_by_ticker(ticker)

    def latest(self, ticker: str) -> PriceTick:
        """Последняя точка тикера. Пустая история — NotFoundError."""

        tick = self._repository.get_latest(ticker)
        if tick is None:
            raise NotFoundError("Нет сохранённой цены для этого тикера")
        return tick

    def history(
        self,
        ticker: str,
        from_ts: int | None,
        to_ts: int | None,
    ) -> list[PriceTick]:
        """Точки в интервале. Достаточно одной границы, from больше to — ValidationError."""

        if from_ts is None and to_ts is None:
            raise ValidationError("Нужна хотя бы одна граница: from или to")
        if from_ts is not None and to_ts is not None and from_ts > to_ts:
            raise ValidationError("Параметр from больше to")
        return self._repository.list_in_range(ticker, from_ts, to_ts)
