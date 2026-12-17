"""Модуль модели: загрузка joblib-артефакта при старте (ЛР№5)."""

from pathlib import Path

import joblib

from app.config import settings

MODEL_PATH = Path(settings.model_dir) / "latency_model.joblib"
_state = {"bundle": None}


def load_model():
    if not MODEL_PATH.exists():
        return None
    _state["bundle"] = joblib.load(MODEL_PATH)
    return _state["bundle"]


def get_model():
    return _state["bundle"]


def is_ready() -> bool:
    return _state["bundle"] is not None
