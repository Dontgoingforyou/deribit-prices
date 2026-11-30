import asyncio

from app.config import Settings
from app.domain.exceptions import DeribitError
from app.domain.models import ALLOWED_TICKERS
from app.infrastructure.celery.app import celery_app
from app.infrastructure.db.repository import PriceRepository
from app.infrastructure.db.session import create_db_engine, create_session_factory
from app.infrastructure.deribit.client import DeribitClient
from app.services.price_collector import PriceCollector


@celery_app.task(
    name="fetch_index_prices",
    autoretry_for=(DeribitError,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def fetch_index_prices() -> None:
    current = Settings()
    engine = create_db_engine(current.database_url)
    session = create_session_factory(engine)()
    try:
        collector = PriceCollector(
            client=DeribitClient(current.deribit_base_url, current.deribit_timeout_seconds),
            repository=PriceRepository(session),
            tickers=ALLOWED_TICKERS,
        )
        asyncio.run(collector.collect())
    finally:
        session.rollback()
        session.close()
        engine.dispose()
