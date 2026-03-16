import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from app.config import Config
from app.domain.repositories.session import MySqlConnection
from app.domain.repositories.utils import migrate_tables
from app.host.api.errors import register_error_handlers
from app.host.api.middleware.session_management import SessionManagementMiddleware
from app.host.api.routes import router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    config = Config()
    logger.info("Initializing database connection...")

    db_connection = MySqlConnection(config.mysql)
    app.state.db_session_factory = db_connection.get_session_factory()

    try:
        migrate_tables(db_connection.get_engine())
        logger.info("Database tables verified/created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")

    logger.info("Application startup complete")
    yield
    logger.info("Shutting down application...")
    app.state.db_session_factory.remove()
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    return FastAPI(
        title="Data Pipeline API",
        description="Mini pipeline de processamento de dados",
        version="0.1.0",
        lifespan=lifespan,
    )


def register_app(app: FastAPI):
    app.add_middleware(SessionManagementMiddleware)
    register_error_handlers(app, logger)
    app.include_router(router)
    return app


app = register_app(create_app())


def run():
    config = Config()
    uvicorn.run(
        "app.host.api.main:app",
        host="0.0.0.0",
        port=8000,
        log_level=config.app.log_level.lower() if hasattr(config.app, "log_level") else "info",
    )


if __name__ == "__main__":
    run()
