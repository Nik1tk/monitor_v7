# -*- coding: utf-8 -*-
"""Генерация датасета (1000 примеров) для цифрового двойника средства мониторинга метрик."""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
n = 1000
series = rng.integers(1, 12, n)
points = rng.integers(60, 5000, n)
window = rng.choice([15, 60, 180, 720], n)
step = rng.choice([5, 15, 30, 60], n)

# время запроса растёт с числом рядов, точек, глубиной окна и шагом
base = 50 + 4 * (4.2 + 0.0031 * points + 2.7 * series + 0.0004 * window + 0.03 * step)
noise = rng.normal(0, 9.5, n)
latency_ms = np.clip(base + noise, 5, None)

df = pd.DataFrame(
    {
        "series": series,
        "points": points,
        "window_minutes": window,
        "step_seconds": step,
        "latency_ms": np.round(latency_ms, 2),
    }
)
out = Path("data")
out.mkdir(exist_ok=True)
df.to_csv(out / "latency.csv", index=False)
print(df.describe().round(2))
print("rows:", len(df), "cols:", len(df.columns))