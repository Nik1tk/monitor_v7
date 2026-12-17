"""Инструментирование Prometheus (7 метрик) — middleware и прикладные счётчики."""
from time import perf_counter

from prometheus_client import Counter, Gauge, Histogram, make_asgi_app

REQUESTS = Counter(
    "http_requests_total",
    "Запросы к API",
    ["method", "route", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Задержка обработки запроса",
    ["route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)
SAMPLES_WRITTEN = Counter("samples_written_total", "Записано измерений", ["target"])
INGEST_ERRORS = Counter(
    "ingest_errors_total", "Ошибки приёма измерений", ["target", "reason"]
)
TARGETS_DOWN = Gauge("targets_down", "Цели, недоступные при последнем опросе")
SCRAPE_DURATION = Gauge("scrape_duration_seconds", "Длительность опроса цели", ["target"])
RULE_EVALUATIONS = Counter(
    "rule_evaluations_total", "Оценки правил алертинга", ["severity", "result"]
)


def instrument(app):
    @app.middleware("http")
    async def observe(request, call_next):
        route = request.scope.get("route")
        name = getattr(route, "path", request.url.path)
        if request.url.path == "/metrics":
            return await call_next(request)
        started = perf_counter()
        response = await call_next(request)
        LATENCY.labels(route=name).observe(perf_counter() - started)
        REQUESTS.labels(
            method=request.method, route=name, status=str(response.status_code)
        ).inc()
        return response

    app.mount("/metrics", make_asgi_app())