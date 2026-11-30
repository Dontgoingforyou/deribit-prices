.PHONY: test up down fetch

test:
	python -m pytest

up:
	docker compose up --build

down:
	docker compose down

fetch:
	docker compose exec worker celery -A app.infrastructure.celery.app:celery_app call fetch_index_prices
