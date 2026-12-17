"""Маршрут прогноза времени запроса (ЛР№5): POST /predict/latency."""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_session
from app.ml.model import get_model, is_ready
from app.models import Sample, Series, Target

router = APIRouter(prefix="/predict", tags=["predict"])
THRESHOLD_MS = 250.0


class LatencyRequest(BaseModel):
    target_id: int
    metric: str = Field(min_length=1, max_length=64)
    minutes: int = Field(default=60, ge=5, le=1440)


def _features(session: Session, req: LatencyRequest):
    target = session.get(Target, req.target_id)
    if target is None:
        raise HTTPException(status_code=404, detail="target not found")
    since = datetime.utcnow() - timedelta(minutes=req.minutes)
    rows, points = session.execute(
        select(
            func.count(func.distinct(Sample.series_id)),
            func.count(Sample.id),
        )
        .select_from(Sample)
        .join(Series, Series.id == Sample.series_id)
        .where(Series.target_id == target.id, Sample.ts >= since)
    ).one()
    window = min(float(req.minutes), 720.0)
    return target, [float(rows or 1), float(points or 0), window, float(target.interval)]


@router.post("/latency")
def predict_latency(req: LatencyRequest, session: Annotated[Session, Depends(get_session)]):
    if not is_ready():
        raise HTTPException(status_code=503, detail="model is not loaded")
    target, features = _features(session, req)
    bundle = get_model()
    value = float(bundle["model"].predict([features])[0])
    return {
        "target_id": target.id,
        "metric": req.metric,
        "features": dict(zip(bundle["features"], features, strict=False)),
        "predicted_latency_ms": round(max(value, 0.0), 2),
        "over_threshold": value > THRESHOLD_MS,
        "threshold_ms": THRESHOLD_MS,
    }
