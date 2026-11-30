from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_price_query
from app.api.schemas import ErrorBody, PriceTickOut
from app.domain.models import MAX_UNIX_TS, PriceTick, TickerName
from app.services.price_query import PriceQuery

router = APIRouter(tags=["prices"])

_ERROR_RESPONSES = {
    422: {"model": ErrorBody, "description": "Нет тикера или тикер не из списка"},
}


def _to_out(tick: PriceTick) -> PriceTickOut:
    return PriceTickOut(ticker=tick.ticker, price=tick.price, ts=tick.ts)


@router.get(
    "/prices",
    response_model=list[PriceTickOut],
    responses=_ERROR_RESPONSES,
    summary="Все сохранённые цены тикера",
)
def list_prices(
    ticker: Annotated[TickerName, Query(description="btc_usd или eth_usd")],
    price_query: PriceQuery = Depends(get_price_query),
) -> list[PriceTickOut]:
    return [_to_out(tick) for tick in price_query.list_all(ticker)]


@router.get(
    "/prices/latest",
    response_model=PriceTickOut,
    responses={
        **_ERROR_RESPONSES,
        404: {"model": ErrorBody, "description": "Для тикера ещё нет записей"},
    },
    summary="Последняя цена тикера",
)
def latest_price(
    ticker: Annotated[TickerName, Query(description="btc_usd или eth_usd")],
    price_query: PriceQuery = Depends(get_price_query),
) -> PriceTickOut:
    return _to_out(price_query.latest(ticker))


@router.get(
    "/prices/history",
    response_model=list[PriceTickOut],
    responses=_ERROR_RESPONSES,
    summary="Цены тикера за интервал",
)
def price_history(
    ticker: Annotated[TickerName, Query(description="btc_usd или eth_usd")],
    from_ts: Annotated[
        int | None,
        Query(
            alias="from",
            ge=0,
            le=MAX_UNIX_TS,
            description="Начало, UNIX-секунды, включительно",
        ),
    ] = None,
    to_ts: Annotated[
        int | None,
        Query(
            alias="to",
            ge=0,
            le=MAX_UNIX_TS,
            description="Конец, UNIX-секунды, включительно",
        ),
    ] = None,
    price_query: PriceQuery = Depends(get_price_query),
) -> list[PriceTickOut]:
    return [_to_out(tick) for tick in price_query.history(ticker, from_ts, to_ts)]
