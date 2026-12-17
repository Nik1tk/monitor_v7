"""Маршрут панелей наблюдения (Т2): POST /dashboards."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.repositories import DashboardRepository
from app.schemas import DashboardCreate, DashboardOut

router = APIRouter(prefix="/dashboards", tags=["dashboards"])


@router.post("", response_model=DashboardOut, status_code=status.HTTP_201_CREATED)
def create_dashboard(payload: DashboardCreate, db: Annotated[Session, Depends(get_session)]):
    repo = DashboardRepository(db)
    user = repo.ensure_user()
    dashboard = repo.add(user.id, payload.title, payload.widgets)
    return DashboardOut(
        id=dashboard.id,
        owner_id=dashboard.owner_id,
        title=dashboard.title,
        widgets=[{"kind": w.kind, "expr": w.expr} for w in dashboard.widgets],
    )
