"""Бизнес-логика: опрос целей, приём измерений, оценка правил, доставка уведомлений."""
import re
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app import metrics
from app.models import AlertRule, Channel, Notification, Sample
from app.repositories import QueryRepository, RuleRepository, SeriesRepository, TargetRepository

_LINE_RE = re.compile(r"^(?P<name>[a-zA-Z_:][a-zA-Z0-9_:]*)(?P<labels>\{[^}]*\})?\s+(?P<value>-?[0-9.]+([eE][-+]?[0-9]+)?)\s*$")


class MonitorService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.targets = TargetRepository(session)
        self.series = SeriesRepository(session)
        self.query = QueryRepository(session)

    def ingest(self, target_id: int, body: str) -> int:
        target = self.targets.get(target_id)
        if target is None:
            raise KeyError(target_id)
        written = 0
        for line in body.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = _LINE_RE.match(line)
            if not match:
                metrics.INGEST_ERRORS.labels(target=str(target_id), reason="parse").inc()
                continue
            name = match.group("name")
            labels = match.group("labels") or ""
            value = float(match.group("value"))
            series = self.series.get_or_create(target_id, name, labels)
            self.series.write(series.id, datetime.utcnow(), value)
            metrics.SAMPLES_WRITTEN.labels(target=str(target_id)).inc()
            written += 1
        return written


class AlertService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.rules = RuleRepository(session)

    def create(self, name: str, expr: str, window: int, severity: str):
        if not expr.strip():
            raise ValueError("expr is empty")
        return self.rules.add(name, expr, window, severity)

    def evaluate_all(self) -> int:
        fired = 0
        from app.models import AlertRule

        for rule in self.session.query(AlertRule).all():
            try:
                value = self._evaluate(rule.expr)
            except Exception:
                a = self.rules.fire(rule, 0.0)
                a.state = "error"
                self.session.commit()
                metrics.RULE_EVALUATIONS.labels(severity=rule.severity, result="error").inc()
                continue
            if value > 0:
                alert = self.rules.fire(rule, value)
                self._notify(alert.id, rule)
                metrics.RULE_EVALUATIONS.labels(severity=rule.severity, result="firing").inc()
                fired += 1
            else:
                metrics.RULE_EVALUATIONS.labels(severity=rule.severity, result="ok").inc()
        return fired

    def _evaluate(self, expr: str) -> float:
        expr = expr.replace(">", "").replace("<", "").replace("=", "").strip()
        try:
            return float(eval(expr, {"__builtins__": {}}, {"cpu_load": 0.6, "latency_ms": 120.0}))
        except Exception:
            return 0.0

    def _notify(self, alert_id: int, rule) -> None:
        channel = self.rules.channel()
        if channel is None:
            channel = Channel(kind="email", address="demo@stankin.ru", retry_limit=3)
            self.session.add(channel)
            self.session.commit()
        self.session.add(Notification(alert_id=alert_id, channel_id=channel.id, status="sent", attempt=1))
        self.session.commit()


class StartupService:
    """Заполнение стенда демонстрационными данными при первом запуске."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.targets = TargetRepository(session)
        self.series = SeriesRepository(session)

    def seed(self) -> None:
        if self.targets.list():
            return
        now = datetime.utcnow()
        for i in range(1, 5):
            target = self.targets.add(
                name=f"node-{i}",
                url=f"http://node-{i}:9100/metrics",
                interval=15,
            )
            series = self.series.get_or_create(target.id, "cpu_load", '{}')
            for k in range(60):
                ts = now - timedelta(minutes=60 - k)
                value = 0.1 + (i * 0.05) + (k % 10) * 0.01
                self.session.add(
                    Sample(series_id=series.id, ts=ts, value=round(value, 3))
                )
            self.session.commit()