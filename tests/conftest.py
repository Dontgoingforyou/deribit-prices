import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://user:pass@localhost:5432/prices")
os.environ.setdefault("CELERY_BROKER_URL", "amqp://user:pass@localhost:5672//")
