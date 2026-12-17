"""Точка входа FastAPI: сборка приложения, маршруты, метрики, модель, стартовые данные."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.templating import Jinja2Templates

from app import metrics
from app.db import SessionFactory, engine
from app.ml.model import load_model
from app.routes import (
    dashboards,
    forecast,
    health,
    predict,
    query,
    rules,
    targets,
)
from app.routes import (
    metrics as metrics_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()
    session = SessionFactory()
    try:
        from app.services import StartupService

        StartupService(session).seed()
    except Exception:
        pass  # seed не должен мешать старту (в тестах БД может быть недоступна)
    finally:
        session.close()
    yield
    engine.dispose()


app = FastAPI(
    title="Средство мониторинга метрик (вариант 7)",
    version="1.0.0",
    lifespan=lifespan,
)
app.templates = Jinja2Templates(directory="templates")

for router in (
    health.router,
    targets.router,
    metrics_router.router,
    query.router,
    rules.router,
    dashboards.router,
    predict.router,
    forecast.router,
):
    app.include_router(router)

metrics.instrument(app)
