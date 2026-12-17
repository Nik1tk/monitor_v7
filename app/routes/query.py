"""Маршрут выборки ряда (Т2): GET /query."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_session
from app.repositories import QueryRepository

router = APIRouter(prefix="/query", tags=["query"])


@router.get("")
def query_series(
    expr: str = Query(min_length=1, max_length=200),
    target: int = Query(...),
    minutes: int = Query(default=60, ge=5, le=1440),
    db: Annotated[Session, Depends(get_session)] = None,
):
    from app.schemas import QueryParams as _Q

    params = _Q(expr=expr, target=target, minutes=minutes)
    samples = QueryRepository(db).points(params.expr, params.target, params.minutes)
    points = [
        {"ts": s.ts.isoformat() + "Z", "value": s.value, "series_id": s.series_id} for s in samples
    ]
    return {"expr": params.expr, "target": params.target, "points": points, "count": len(points)}
