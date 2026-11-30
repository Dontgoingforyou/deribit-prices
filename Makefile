.PHONY: test up down

test:
	python -m pytest

up:
	docker compose up --build

down:
	docker compose down
