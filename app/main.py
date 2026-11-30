import logging

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routes.prices import router
from app.config import Settings
from app.infrastructure.db.session import create_db_engine, create_session_factory

logging.basicConfig(level=logging.INFO)


def create_app(settings: Settings | None = None) -> FastAPI:
    current = settings or Settings()
    engine = create_db_engine(current.database_url)
    app = FastAPI(title="Котировки Deribit", version="1.0.0")
    app.state.session_factory = create_session_factory(engine)

    @app.get("/health", summary="Проверка живости")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(router)
    register_exception_handlers(app)
    return app


app = create_app()
