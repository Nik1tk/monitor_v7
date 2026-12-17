"""Маршруты измерений (Т1): POST /metrics/{target_id} — приём text exposition."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.metrics import INGEST_ERRORS
from app.services import MonitorService

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.post("/{target_id}", status_code=status.HTTP_202_ACCEPTED)
async def ingest_metrics(
    target_id: int, request: Request, db: Annotated[Session, Depends(get_session)]
):
    body = (await request.body()).decode("utf-8", errors="replace")
    service = MonitorService(db)
    try:
        written = service.ingest(target_id, body)
    except KeyError:
        INGEST_ERRORS.labels(target=str(target_id), reason="no_target").inc()
        raise HTTPException(status.HTTP_404_NOT_FOUND, "цель не найдена") from None
    return {"accepted": written, "target_id": target_id}
