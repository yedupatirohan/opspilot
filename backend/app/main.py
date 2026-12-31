from fastapi import FastAPI

from app.api import auth, documents, health, incidents, insights, investigations
from app.core.config import get_settings


def create_app() -> FastAPI:
    app = FastAPI(title=get_settings().app_name, version="0.1.0")
    app.include_router(health.router)
    app.include_router(incidents.router)
    app.include_router(documents.router)
    app.include_router(investigations.router)
    app.include_router(insights.router)
    app.include_router(auth.router)
    return app


app = create_app()
