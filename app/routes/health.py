"""Маршрут /health: 200 при доступной БД, 503 при отказе, время работы, модель."""

from time import perf_counter
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db import get_session
from app.ml.model import is_ready

router = APIRouter()
STARTED = perf_counter()


@router.get("/health")
def health(session: Annotated[Session, Depends(get_session)]):
    try:
        session.execute(text("SELECT 1"))
    except OperationalError:
        raise HTTPException(status_code=503, detail="db unavailable") from None
    return {
        "status": "ok",
        "db": "up",
        "uptime_s": round(perf_counter() - STARTED, 1),
        "model": "ready" if is_ready() else "absent",
    }
