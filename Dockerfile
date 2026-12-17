FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Сначала зависимости — отдельным слоем, чтобы кэш не сбрасывался при правках кода.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Генерация датасета и обучение модели при сборке образа:
# data/latency.csv и models/latency_model.joblib попадают в образ,
# поэтому /predict/latency работает сразу после старта.
COPY scripts ./scripts
RUN mkdir -p data models && \
    python scripts/make_dataset.py && \
    python scripts/train.py

COPY app ./app
COPY alembic.ini ./
COPY migrations ./migrations
COPY templates ./templates

# Непривилегированный пользователь.
RUN useradd -m -u 1001 monitor \
    && chown -R monitor:monitor /app
USER monitor

EXPOSE 8000

# /health проверяет не только процесс, но и доступность БД (SELECT 1).
HEALTHCHECK --interval=30s --timeout=5s --retries=3 --start-period=40s \
    CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8000/health', timeout=4)"

# Миграции применяются до запуска uvicorn; при отсутствии миграции схема
# создаётся из метаданных моделей (app/init_db.py).
CMD ["sh", "-c", "alembic upgrade head || python -m app.init_db; exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]