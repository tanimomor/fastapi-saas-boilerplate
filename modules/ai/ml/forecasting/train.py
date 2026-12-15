"""Simple exponential smoothing: the forecast is a weighted average where recent
days count more. `alpha` (how much more) is chosen by trying values on the
history. Small and explainable; replace with a stronger model when data grows."""

from typing import Any

ALPHAS = [round(0.05 * i, 2) for i in range(1, 20)]


def _smooth(series: list[int], alpha: float) -> tuple[float, float]:
    """Returns the final level and the squared error of one-step-ahead forecasts."""
    level = float(series[0])
    error = 0.0
    for value in series[1:]:
        error += (value - level) ** 2
        level = alpha * value + (1 - alpha) * level
    return level, error


def fit(series: list[int]) -> dict[str, Any]:
    if len(series) < 2:
        raise ValueError("need at least 2 days of history")
    best_alpha, (best_level, best_error) = ALPHAS[0], _smooth(series, ALPHAS[0])
    for alpha in ALPHAS[1:]:
        level, error = _smooth(series, alpha)
        if error < best_error:
            best_alpha, best_level, best_error = alpha, level, error
    return {
        "kind": "exponential_smoothing",
        "alpha": best_alpha,
        "level": best_level,
        "mse": best_error / (len(series) - 1),
        "trained_on_days": len(series),
    }
