"""Pydantic-схемы запросов и ответов (валидация 422 единым форматом FastAPI)."""

from pydantic import BaseModel, Field, field_validator


class TargetBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    url: str = Field(max_length=255)

    @field_validator("url")
    @classmethod
    def check_http(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("адрес должен начинаться с http(s)://")
        return v


class TargetCreate(TargetBase):
    interval: int = Field(default=15, ge=15, le=86400, description="сек")


class TargetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    url: str | None = Field(default=None, max_length=255)
    interval: int | None = Field(default=None, ge=15, le=86400)
    enabled: bool | None = None

    @field_validator("url")
    @classmethod
    def check_http(cls, v: str | None) -> str | None:
        if v is not None and not v.startswith(("http://", "https://")):
            raise ValueError("адрес должен начинаться с http(s)://")
        return v


class TargetOut(TargetBase):
    id: int
    interval: int
    enabled: bool
    model_config = {"from_attributes": True}


class TargetListOut(BaseModel):
    items: list[TargetOut]
    total: int


class RuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    expr: str = Field(min_length=1, max_length=400)
    window: int = Field(default=300, gt=0, le=86400)
    severity: str = Field(default="warning", pattern="^(info|warning|critical)$")


class RuleOut(RuleCreate):
    id: int
    model_config = {"from_attributes": True}


class AlertOut(BaseModel):
    id: int
    rule_id: int
    fired_at: str
    value: float
    state: str
    model_config = {"from_attributes": True}


class DashboardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    widgets: list[dict] = Field(default_factory=list, max_length=50)


class DashboardOut(BaseModel):
    id: int
    owner_id: int
    title: str
    widgets: list[dict] = Field(default_factory=list)
    model_config = {"from_attributes": True}


class QueryParams(BaseModel):
    expr: str = Field(min_length=1, max_length=200)
    target: int
    minutes: int = Field(default=60, ge=5, le=1440)


class DiagnosticOut(BaseModel):
    status: str
    db: str
    uptime_s: float = 0.0
    model: str | None = None
