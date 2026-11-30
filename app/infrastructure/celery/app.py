from celery import Celery

from app.config import Settings

settings = Settings()

celery_app = Celery("prices", broker=settings.celery_broker_url)
celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "fetch-index-prices-every-minute": {
            "task": "fetch_index_prices",
            "schedule": 60.0,
        }
    },
)

from app.infrastructure.celery import tasks as tasks  # noqa: E402,F401
