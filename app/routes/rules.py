"""Маршруты правил алертинга (Т3): POST /rules, GET /rules/{id}/alerts."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.repositories import RuleRepository
from app.schemas import AlertOut, RuleCreate, RuleOut
from app.services import AlertService

router = APIRouter(prefix="/rules", tags=["rules"])


@router.post("", response_model=RuleOut, status_code=status.HTTP_201_CREATED)
def create_rule(payload: RuleCreate, db: Annotated[Session, Depends(get_session)]):
    return AlertService(db).create(payload.name, payload.expr, payload.window, payload.severity)


@router.get("/{rule_id}/alerts", response_model=list[AlertOut])
def rule_alerts(rule_id: int, db: Annotated[Session, Depends(get_session)]):
    repo = RuleRepository(db)
    if repo.get(rule_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "правило не найдено")
    return repo.history(rule_id)
