"""Forecasting glue over the models package — keeps callers thin.

No UI / plotting dependencies.
"""

from __future__ import annotations

import pandas as pd

from ..models import forecasting as fc

MODELS = fc.MODELS


def run_forecast(
    series: pd.Series,
    model_name: str,
    horizon: int = 12,
    lags: list[int] | None = None,
    test_size: int = 12,
) -> fc.ForecastResult:
    """Fit + backtest + project. Thin wrapper for the UI / CLI."""
    return fc.forecast(series, model_name, horizon=horizon, lags=lags, test_size=test_size)


def compare_models(
    series: pd.Series, lags: list[int] | None = None, test_size: int = 12,
    include_sarima: bool = True,
) -> pd.DataFrame:
    """Backtest every registered model (incl. naive baselines + SARIMA) and rank
    by MASE.

    Columns: Model, MAE, RMSE, MASE, sMAPE. MASE < 1 means the model beats the
    seasonal-naive baseline. SARIMA is evaluated with the same one-step-ahead
    walk-forward and metric, so the comparison is apples-to-apples.
    """
    cols = ["Model", "MAE", "RMSE", "MASE", "sMAPE"]
    rows = []
    for name in MODELS:
        _, _, metrics = fc.backtest(series, name, lags=lags, test_size=test_size)
        if "error" in metrics:
            continue
        rows.append({"Model": name, "MAE": metrics["MAE"], "RMSE": metrics["RMSE"],
                     "MASE": metrics["MASE"], "sMAPE": metrics["sMAPE"]})

    if include_sarima:
        try:
            from . import seasonality
            _, _, sm = seasonality.sarima_backtest(series, test_size=test_size, auto=True)
            if "error" not in sm:
                rows.append({"Model": "SARIMA (auto)", "MAE": sm["MAE"], "RMSE": sm["RMSE"],
                             "MASE": sm["MASE"], "sMAPE": sm["sMAPE"]})
        except Exception:  # never let SARIMA break the bake-off
            pass

    if not rows:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(rows).sort_values("MASE").reset_index(drop=True)
