from typing import Any


def forecast(model: dict[str, Any], days: int) -> list[float]:
    """Exponential smoothing forecasts the same level for every future day."""
    if model.get("kind") != "exponential_smoothing":
        raise ValueError(f"unknown model kind {model.get('kind')}")
    return [round(float(model["level"]), 2)] * days
