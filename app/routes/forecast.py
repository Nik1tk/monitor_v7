"""Страница визуализации прогноза (ЛР№5): GET /forecast."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.db import get_session
from app.repositories import TargetRepository

router = APIRouter()


@router.get("/forecast", response_class=HTMLResponse)
def forecast_page(request: Request, db: Annotated[Session, Depends(get_session)]):
    targets = TargetRepository(db).list()
    return request.app.templates.TemplateResponse(
        "forecast.html",
        {
            "request": request,
            "targets": [{"id": t.id, "name": t.name, "url": t.url} for t in targets],
        },
    )
