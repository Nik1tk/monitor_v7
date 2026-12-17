"""Маршруты целей опроса (Т1): POST/GET/PATCH/DELETE /targets."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_session
from app.repositories import TargetRepository
from app.schemas import TargetCreate, TargetListOut, TargetOut, TargetUpdate

router = APIRouter(prefix="/targets", tags=["targets"])


@router.post("", response_model=TargetOut, status_code=status.HTTP_201_CREATED)
def create_target(payload: TargetCreate, db: Annotated[Session, Depends(get_session)]):
    repo = TargetRepository(db)
    if repo.by_url(payload.url) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "цель с таким адресом уже существует")
    return repo.add(payload.name, payload.url, payload.interval)


@router.get("", response_model=TargetListOut)
def list_targets(enabled: bool | None = None, db: Annotated[Session, Depends(get_session)] = None):
    items = TargetRepository(db).list(enabled=enabled)
    return {"items": items, "total": len(items)}


@router.get("/{target_id}", response_model=TargetOut)
def get_target(target_id: int, db: Annotated[Session, Depends(get_session)]):
    target = TargetRepository(db).get(target_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "цель не найдена")
    return target


@router.patch("/{target_id}", response_model=TargetOut)
def update_target(
    target_id: int,
    payload: TargetUpdate,
    db: Annotated[Session, Depends(get_session)],
):
    repo = TargetRepository(db)
    target = repo.get(target_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "цель не найдена")
    if payload.url is not None and payload.url != target.url:
        existing = repo.by_url(payload.url)
        if existing is not None and existing.id != target.id:
            raise HTTPException(status.HTTP_409_CONFLICT, "цель с таким адресом уже существует")
    return repo.update(
        target,
        name=payload.name,
        url=payload.url,
        interval=payload.interval,
        enabled=payload.enabled,
    )


@router.delete("/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_target(target_id: int, db: Annotated[Session, Depends(get_session)]):
    repo = TargetRepository(db)
    if not repo.remove(target_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "цель не найдена")
