# Котировки Deribit

Раз в минуту сохраняет index price `btc_usd` и `eth_usd` с [Deribit](https://docs.deribit.com/api-reference/market-data/public-get_index_price) в PostgreSQL и отдаёт их через FastAPI.

Стек: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL, Celery, RabbitMQ, aiohttp.

## Запуск

Скопируйте `.env.example` в `.env` и подставьте пароли PostgreSQL и RabbitMQ. В пароле не используйте `@` и `:`.

```bash
cp .env.example .env
docker compose up --build
```

API: http://localhost:8000 , описание методов: http://localhost:8000/docs .

Перед uvicorn и Celery выполняется `alembic upgrade head`. Остановка:

```bash
docker compose down
```

Порт базы снаружи закрыт. Первая запись появляется в течение минуты. Разовый сбор:

```bash
docker compose exec worker celery -A app.infrastructure.celery.app:celery_app call fetch_index_prices
```

Переменные: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `RABBITMQ_USER`, `RABBITMQ_PASSWORD`, `DERIBIT_BASE_URL`, `DERIBIT_TIMEOUT_SECONDS`. Compose собирает из них `DATABASE_URL` и `CELERY_BROKER_URL`.

## API

У каждого метода обязателен query-параметр `ticker`: `btc_usd` или `eth_usd`.

```bash
curl "http://localhost:8000/prices?ticker=btc_usd"
curl "http://localhost:8000/prices/latest?ticker=btc_usd"
curl "http://localhost:8000/prices/history?ticker=btc_usd&from=1700000000&to=1700003600"
```

- `GET /prices` — все точки тикера, новые сверху.
- `GET /prices/latest` — последняя цена. Если записей нет — `404`.
- `GET /prices/history` — интервал UNIX-секунд. `from` и `to` включительны, достаточно одной границы. Если `from` больше `to` — `422`.

Нет `ticker` или другое значение — `422`. Цена в JSON — десятичная строка. `ts` — UNIX-секунды. `GET /health` не обращается ни к базе, ни к бирже.

## Тесты

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Тесты не поднимают PostgreSQL и не вызывают Deribit.

## Устройство

`DeribitClient` ходит на биржу. `PriceCollector` сохраняет тикеры по одному. `PriceRepository` держит SQL. `PriceQuery` читает для API. Beat раз в 60 секунд вызывает `fetch_index_prices` в отдельном воркере.

## Design decisions

Index price берётся с прода, метод `public/get_index_price`, поле `result.index_price`.

Цена хранится как `numeric(20, 8)` и в JSON уходит строкой. Время записи — UNIX-секунды в момент успешного ответа, в той же единице, что фильтр `from`/`to`.

Клиент биржи на aiohttp. Задача Celery синхронная и один раз вызывает `asyncio.run`. API и воркер используют одну синхронную сессию SQLAlchemy.

В compose четыре сервиса: `api`, `worker` с beat, `rabbitmq`, `postgres`. Celery нужен брокер, beat живёт в процессе воркера. Пароли задаются в `.env`, в код и в образ они не входят.

Сбой одного тикера не отменяет запись другого. Если не сохранился ни один, Celery повторяет задачу до трёх раз. Методы чтения отдают то, что уже лежит в базе.

Адрес биржи принимается только для `www.deribit.com` и `test.deribit.com` по HTTPS. Редиректы выключены, тело ответа ограничено 64 КБ. Неожиданный сбой клиент видит как `internal_error`.
