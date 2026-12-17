# -*- coding: utf-8 -*-
"""Модели данных (10 таблиц): Т1 — цели/ряды/измерения, Т2 — панели,
Т3 — правила/срабатывания/уведомления. Ограничения повторяют ER-диаграммы ЛР№1."""
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Target(Base):
    __tablename__ = "targets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    url: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    interval: Mapped[int] = mapped_column(Integer, default=15)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    series: Mapped[list["Series"]] = relationship(
        back_populates="target", cascade="all, delete-orphan"
    )


class Series(Base):
    __tablename__ = "series"
    __table_args__ = (UniqueConstraint("target_id", "metric", name="uq_series_metric"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    target_id: Mapped[int] = mapped_column(ForeignKey("targets.id", ondelete="CASCADE"))
    metric: Mapped[str] = mapped_column(String(200), nullable=False)
    labels: Mapped[str] = mapped_column(String(400), default="")

    target: Mapped["Target"] = relationship(back_populates="series")
    samples: Mapped[list["Sample"]] = relationship(
        back_populates="series", cascade="all, delete-orphan"
    )


class Sample(Base):
    __tablename__ = "samples"
    __table_args__ = (Index("ix_samples_series_ts", "series_id", "ts"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    series_id: Mapped[int] = mapped_column(ForeignKey("series.id", ondelete="CASCADE"))
    ts: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)

    series: Mapped["Series"] = relationship(back_populates="samples")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(16), default="viewer")

    dashboards: Mapped[list["Dashboard"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )


class Dashboard(Base):
    __tablename__ = "dashboards"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(120), nullable=False)

    owner: Mapped["User"] = relationship(back_populates="dashboards")
    widgets: Mapped[list["Widget"]] = relationship(
        back_populates="dashboard", cascade="all, delete-orphan"
    )


class Widget(Base):
    __tablename__ = "widgets"

    id: Mapped[int] = mapped_column(primary_key=True)
    dashboard_id: Mapped[int] = mapped_column(ForeignKey("dashboards.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    expr: Mapped[str] = mapped_column(String(400), nullable=False)

    dashboard: Mapped["Dashboard"] = relationship(back_populates="widgets")


class AlertRule(Base):
    __tablename__ = "rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    expr: Mapped[str] = mapped_column(String(400), nullable=False)
    window: Mapped[int] = mapped_column(Integer, default=300)
    severity: Mapped[str] = mapped_column(String(16), default="warning")

    alerts: Mapped[list["Alert"]] = relationship(
        back_populates="rule", cascade="all, delete-orphan"
    )


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    rule_id: Mapped[int] = mapped_column(ForeignKey("rules.id", ondelete="CASCADE"))
    fired_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    value: Mapped[float] = mapped_column(Float)
    state: Mapped[str] = mapped_column(String(16), default="firing")

    rule: Mapped["AlertRule"] = relationship(back_populates="alerts")
    notifications: Mapped[list["Notification"]] = relationship(
        back_populates="alert", cascade="all, delete-orphan"
    )


class Channel(Base):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    address: Mapped[str] = mapped_column(String(200), nullable=False)
    retry_limit: Mapped[int] = mapped_column(Integer, default=3)

    notifications: Mapped[list["Notification"]] = relationship(back_populates="channel")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id", ondelete="CASCADE"))
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id"))
    status: Mapped[str] = mapped_column(String(16), default="pending")
    attempt: Mapped[int] = mapped_column(Integer, default=0)

    alert: Mapped["Alert"] = relationship(back_populates="notifications")
    channel: Mapped["Channel"] = relationship(back_populates="notifications")