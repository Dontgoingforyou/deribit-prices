from collections.abc import Iterator

from fastapi import Request

from app.infrastructure.db.repository import PriceRepository
from app.services.price_query import PriceQuery


def get_price_query(request: Request) -> Iterator[PriceQuery]:
    session = request.app.state.session_factory()
    try:
        yield PriceQuery(PriceRepository(session))
    finally:
        session.rollback()
        session.close()
