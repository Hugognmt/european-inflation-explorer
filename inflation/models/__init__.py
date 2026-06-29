"""Forecasting models and backtesting for inflation series."""

from .forecasting import (  # noqa: F401
    MODELS,
    ForecastResult,
    backtest,
    build_supervised,
    forecast,
)

__all__ = [
    "MODELS",
    "ForecastResult",
    "build_supervised",
    "backtest",
    "forecast",
]
