"""Репозитории доступа к данным через SQLAlchemy."""
from datetime import datetime, timedelta

from sqlalchemy import delete, desc, func, select
from sqlalchemy.orm import Session

from app.models import Alert, AlertRule, Channel, Dashboard, Sample, Series, Target, User, Widget


class TargetRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, name: str, url: str, interval: int) -> Target:
        target = Target(name=name, url=url, interval=interval)
        self.session.add(target)
        self.session.commit()
        self.session.refresh(target)
        return target

    def by_url(self, url: str) -> Target | None:
        return self.session.execute(
            select(Target).where(Target.url == url)
        ).scalar_one_or_none()

    def get(self, target_id: int) -> Target | None:
        return self.session.get(Target, target_id)

    def list(self, enabled: bool | None = None) -> list[Target]:
        stmt = select(Target).order_by(Target.id)
        if enabled is not None:
            stmt = stmt.where(Target.enabled == enabled)
        return list(self.session.execute(stmt).scalars().all())

    def update(self, target: Target, **values) -> Target:
        for key, value in values.items():
            if value is not None:
                setattr(target, key, value)
        self.session.commit()
        self.session.refresh(target)
        return target

    def remove(self, target_id: int) -> bool:
        target = self.get(target_id)
        if target is None:
            return False
        self.session.delete(target)
        self.session.commit()
        return True


class SeriesRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def by_target_metric(self, target_id: int, metric: str) -> Series | None:
        return self.session.execute(
            select(Series).where(Series.target_id == target_id, Series.metric == metric)
        ).scalar_one_or_none()

    def get_or_create(self, target_id: int, metric: str, labels: str) -> Series:
        series = self.by_target_metric(target_id, metric)
        if series is None:
            series = Series(target_id=target_id, metric=metric, labels=labels)
            self.session.add(series)
            self.session.commit()
            self.session.refresh(series)
        return series

    def write(self, series_id: int, ts: datetime, value: float) -> Sample:
        sample = Sample(series_id=series_id, ts=ts, value=value)
        self.session.add(sample)
        self.session.commit()
        self.session.refresh(sample)
        return sample


class QueryRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def points(self, metric: str, target_id: int, minutes: int) -> list[Sample]:
        since = datetime.utcnow() - timedelta(minutes=minutes)
        stmt = (
            select(Sample)
            .join(Series, Series.id == Sample.series_id)
            .where(
                Series.metric == metric,
                Series.target_id == target_id,
                Sample.ts >= since,
            )
            .order_by(Sample.ts)
        )
        return list(self.session.execute(stmt).scalars().all())

    def counts(self, target_id: int, minutes: int):
        since = datetime.utcnow() - timedelta(minutes=minutes)
        stmt = (
            select(
                func.count(func.distinct(Sample.series_id)),
                func.count(Sample.id),
            )
            .select_from(Sample)
            .join(Series, Series.id == Sample.series_id)
            .where(Series.target_id == target_id, Sample.ts >= since)
        )
        return self.session.execute(stmt).one()


class RuleRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, name: str, expr: str, window: int, severity: str) -> AlertRule:
        rule = AlertRule(name=name, expr=expr, window=window, severity=severity)
        self.session.add(rule)
        self.session.commit()
        self.session.refresh(rule)
        return rule

    def get(self, rule_id: int) -> AlertRule | None:
        return self.session.get(AlertRule, rule_id)

    def fire(self, rule: AlertRule, value: float) -> Alert:
        alert = Alert(rule_id=rule.id, value=value, state="firing")
        self.session.add(alert)
        self.session.commit()
        self.session.refresh(alert)
        return alert

    def history(self, rule_id: int) -> list[Alert]:
        return list(
            self.session.execute(
                select(Alert)
                .where(Alert.rule_id == rule_id)
                .order_by(desc(Alert.fired_at))
            )
            .scalars()
            .all()
        )

    def channel(self, kind: str = "email") -> Channel | None:
        return self.session.execute(
            select(Channel).where(Channel.kind == kind)
        ).scalars().first()


class DashboardRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def ensure_user(self, login: str = "demo", role: str = "admin") -> User:
        user = self.session.execute(
            select(User).where(User.login == login)
        ).scalars().first()
        if user is None:
            user = User(login=login, role=role)
            self.session.add(user)
            self.session.commit()
            self.session.refresh(user)
        return user

    def add(self, user_id: int, title: str, widgets: list[dict]) -> Dashboard:
        dashboard = Dashboard(owner_id=user_id, title=title)
        self.session.add(dashboard)
        self.session.flush()
        for item in widgets:
            self.session.add(
                Widget(
                    dashboard_id=dashboard.id,
                    kind=str(item.get("kind", "graph")),
                    expr=str(item.get("expr", "")),
                )
            )
        self.session.commit()
        self.session.refresh(dashboard)
        return dashboard

    def get(self, dashboard_id: int) -> Dashboard | None:
        return self.session.get(Dashboard, dashboard_id)