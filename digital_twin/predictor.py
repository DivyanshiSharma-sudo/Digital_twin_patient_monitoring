import numpy as np
from monitoring.health_analyzer import classify
from monitoring.vitals_generator import VitalsGenerator

PENALTY = {"normal": 0, "warning": 8, "critical": 22}


def health_score(state):
    """0-100 score: starts at 100 and loses points for each abnormal vital."""
    score = 100 - sum(PENALTY[classify(v, x)] for v, x in state.items())
    return max(0, min(100, score))


def forecast(history, vital, steps=10, window=15):
    """Linear-trend forecast. Returns (predicted_values, slope) or None."""
    values = [r[vital] for r in list(history)[-window:]]
    if len(values) < 5:
        return None
    x = np.arange(len(values))
    slope, intercept = np.polyfit(x, values, 1)
    future_x = np.arange(len(values), len(values) + steps)
    low, high = VitalsGenerator.LIMITS[vital]
    predicted = np.clip(intercept + slope * future_x, low, high)
    return [round(float(p), 1) for p in predicted], float(slope)


def time_to_critical(history, vital, seconds_per_reading, horizon=30):
    """Seconds until the forecast crosses into critical, or None."""
    result = forecast(history, vital, steps=horizon)
    if result is None:
        return None
    if classify(vital, history[-1][vital]) == "critical":
        return None
    for i, value in enumerate(result[0], start=1):
        if classify(vital, value) == "critical":
            return round(i * seconds_per_reading)
    return None
