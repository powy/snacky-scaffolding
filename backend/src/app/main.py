"""Assembles the application: its settings, routers and, later, adapters and error handlers."""

from fastapi import FastAPI

from app.core import health
from app.core.config import Settings, load_settings


def create_app(settings: Settings) -> FastAPI:
    application = FastAPI(title="Application API")
    application.state.settings = settings
    application.include_router(health.router)
    return application


# Importing this module builds the application from the environment and starts nothing:
# the OpenAPI schema is produced from it with no database (ADR-0029).
app = create_app(load_settings())
