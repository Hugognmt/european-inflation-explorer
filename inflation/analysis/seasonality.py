"""Seasonality analytics: seasonal pattern, X-13ARIMA-SEATS adjustment, SARIMA.

Built on statsmodels. No UI / plotting dependencies.

Notes on X-13ARIMA-SEATS
------------------------
``statsmodels.tsa.x13.x13_arima_analysis`` is a *wrapper* around the US Census
Bureau's ``x13as`` executable — it is not pure Python and the binary is not
pip-installable. If the binary is available (on ``PATH`` or pointed to by the
``X13PATH`` environment variable) we run the genuine X-13ARIMA-SEATS method;
otherwise we fall back to an STL-based seasonal adjustment and say so, so the
view is always usable.

To enable the real method: download X-13ARIMA-SEATS from the Census Bureau,
unzip it, and set ``X13PATH`` to the folder containing ``x13as`` / ``x13as.exe``.
"""

from __future__ import annotations

import os
import shutil
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .statistician import _as_monthly_series, ljung_box, stl_decomposition

PERIOD = 12  # monthly data
CALENDAR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
            "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# --------------------------------------------------------------------------- #
# Seasonal pattern & strength (STL-based, always available)
# --------------------------------------------------------------------------- #
def seasonal_pattern(series: pd.Series) -> pd.DataFrame:
    """Average seasonal effect by calendar month (from STL).

    Returns columns: month (Jan…Dec), seasonal (mean STL seasonal component).
    """
    decomp = stl_decomposition(series, period=PERIOD)
    if decomp.empty:
        return pd.DataFrame(columns=["month", "seasonal"])
    seas = decomp["seasonal"]
    by_month = (
        pd.DataFrame({"m": seas.index.month, "seasonal": seas.values})
        .groupby("m")["seasonal"].mean()
        .reindex(range(1, 13))
    )
    return pd.DataFrame({"month": CALENDAR, "seasonal": by_month.values})


def seasonal_strength(series: pd.Series) -> float | None:
    """Hyndman's seasonal strength: 1 - Var(resid) / Var(seasonal + resid).

    0 = no seasonality, →1 = strongly seasonal. None if undecomposable.
    """
    decomp = stl_decomposition(series, period=PERIOD)
    if decomp.empty:
        return None
    resid = decomp["resid"].dropna()
    sr = (decomp["seasonal"] + decomp["resid"]).dropna()
    if sr.var() == 0:
        return 0.0
    return float(max(0.0, 1.0 - resid.var() / sr.var()))


# --------------------------------------------------------------------------- #
# X-13ARIMA-SEATS seasonal adjustment (with STL fallback)
# --------------------------------------------------------------------------- #
def x13_available() -> bool:
    if os.environ.get("X13PATH"):
        return True
    return any(shutil.which(exe) for exe in ("x13as", "x13as.exe", "x12a", "x12a.exe"))


@dataclass
class SeasonalAdjustment:
    observed: pd.Series
    seasonally_adjusted: pd.Series
    seasonal: pd.Series
    trend: pd.Series
    method: str
    note: str = ""


def x13_adjustment(series: pd.Series) -> SeasonalAdjustment:
    """Seasonally adjust a monthly series with X-13ARIMA-SEATS if available,
    else with STL. Additive decomposition (suits annual-rate series)."""
    s = _as_monthly_series(series)

    if x13_available():
        try:
            from statsmodels.tsa.x13 import x13_arima_analysis

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                res = x13_arima_analysis(s)
            seasadj = res.seasadj
            seasonal = s - seasadj
            return SeasonalAdjustment(
                observed=s, seasonally_adjusted=seasadj, seasonal=seasonal,
                trend=res.trend, method="X-13ARIMA-SEATS",
                note="Official X-13ARIMA-SEATS (Census Bureau binary).",
            )
        except Exception as exc:  # binary present but call failed
            note = f"X-13 binary found but failed ({exc}); used STL fallback."
    else:
        note = ("X-13 binary not found — used STL fallback. Set the X13PATH "
                "environment variable to the X-13ARIMA-SEATS folder to enable the "
                "official method.")

    decomp = stl_decomposition(s, period=PERIOD)
    if decomp.empty:
        return SeasonalAdjustment(s, s, s * 0, s, "STL (insufficient data)", note)
    seasadj = s - decomp["seasonal"]
    return SeasonalAdjustment(
        observed=s, seasonally_adjusted=seasadj, seasonal=decomp["seasonal"],
        trend=decomp["trend"], method="STL (fallback)", note=note,
    )


# --------------------------------------------------------------------------- #
# SARIMA (Seasonal ARIMA) model
# --------------------------------------------------------------------------- #
@dataclass
class SarimaResult:
    history: pd.Series
    fitted: pd.Series
    forecast: pd.Series
    ci_lower: pd.Series
    ci_upper: pd.Series
    order: tuple
    seasonal_order: tuple
    aic: float = float("nan")
    holdout_mae: float | None = None
    metrics: dict = field(default_factory=dict)
    resid: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    ljung_box: pd.DataFrame = field(default_factory=pd.DataFrame)


def _fit_sarima(train: pd.Series, order: tuple, seasonal_order: tuple):
    """Fit a SARIMAX model with warnings/convergence noise suppressed."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = SARIMAX(train, order=order, seasonal_order=seasonal_order,
                        enforce_stationarity=False, enforce_invertibility=False)
        return model.fit(disp=False)


def auto_sarima(
    series: pd.Series,
    max_pq: int = 2,
    max_PQ: int = 1,
    seasonal_period: int = 12,
) -> tuple[tuple, tuple, float]:
    """Pick (p,d,q)(P,D,Q,s) orders by minimising AIC over a small grid.

    The differencing orders are **derived first** (so we don't grid over them):
    ``d`` from the ADF+KPSS stationarity verdict and ``D`` from the seasonal
    strength. Only p, q, P, Q are searched (``(max_pq+1)^2 * (max_PQ+1)^2``
    fits, e.g. 36 by default instead of 144). Returns
    ``(order, seasonal_order, best_aic)``; falls back to a sensible default if
    every candidate fails to fit.
    """
    from .statistician import stationarity_report

    s = _as_monthly_series(series)
    rep = stationarity_report(s)
    d = rep.get("recommended_d", 1) if "error" not in rep else 1
    strength = seasonal_strength(s) or 0.0
    D = 1 if strength >= 0.3 else 0

    best = (float("inf"), (1, d, 1), (1, D, 1, seasonal_period))
    for p in range(max_pq + 1):
        for q in range(max_pq + 1):
            for P in range(max_PQ + 1):
                for Q in range(max_PQ + 1):
                    order = (p, d, q)
                    sorder = (P, D, Q, seasonal_period)
                    try:
                        aic = float(_fit_sarima(s, order, sorder).aic)
                    except Exception:
                        continue
                    if np.isfinite(aic) and aic < best[0]:
                        best = (aic, order, sorder)
    return best[1], best[2], best[0]


def sarima_forecast(
    series: pd.Series,
    order: tuple = (1, 1, 1),
    seasonal_order: tuple = (1, 1, 1, 12),
    horizon: int = 12,
    holdout: int = 12,
    auto: bool = False,
) -> SarimaResult:
    """Fit a SARIMA(p,d,q)(P,D,Q,s) model, project ``horizon`` months with a
    confidence band, and report a holdout MAE for an honest accuracy read.

    With ``auto=True`` the (p,d,q)(P,D,Q,s) orders are chosen by AIC first.
    The fitted residuals and a Ljung-Box white-noise test are also returned.
    """
    s = _as_monthly_series(series)
    empty = pd.Series(dtype=float)
    if len(s) < 2 * seasonal_order[3] + 6:
        return SarimaResult(s, empty, empty, empty, empty, order, seasonal_order,
                            metrics={"error": "Not enough history for this seasonal order."})

    selected = False
    if auto:
        order, seasonal_order, _ = auto_sarima(s, seasonal_period=seasonal_order[3])
        selected = True

    res = _fit_sarima(s, order, seasonal_order)
    fc = res.get_forecast(steps=horizon)
    mean = fc.predicted_mean
    ci = fc.conf_int(alpha=0.05)
    future_idx = pd.date_range(s.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    mean.index = future_idx
    ci.index = future_idx

    holdout_mae = None
    if holdout and len(s) > holdout + 2 * seasonal_order[3]:
        try:
            res_h = _fit_sarima(s.iloc[:-holdout], order, seasonal_order)
            pred = res_h.get_forecast(steps=holdout).predicted_mean
            holdout_mae = float(np.mean(np.abs(pred.values - s.iloc[-holdout:].values)))
        except Exception:
            holdout_mae = None

    metrics = {"AIC": round(float(res.aic), 1)}
    if holdout_mae is not None:
        metrics["holdout_MAE"] = round(holdout_mae, 3)
    if selected:
        metrics["selected_order"] = f"{order}{seasonal_order}"

    # Residual diagnostics — drop the first observations that are pure burn-in.
    resid = pd.Series(res.resid).iloc[seasonal_order[3]:]

    return SarimaResult(
        history=s,
        fitted=res.fittedvalues,
        forecast=mean,
        ci_lower=ci.iloc[:, 0],
        ci_upper=ci.iloc[:, 1],
        order=order,
        seasonal_order=seasonal_order,
        aic=float(res.aic),
        holdout_mae=holdout_mae,
        metrics=metrics,
        resid=resid,
        ljung_box=ljung_box(resid),
    )


def sarima_backtest(
    series: pd.Series,
    test_size: int = 12,
    order: tuple | None = None,
    seasonal_order: tuple | None = None,
    seasonal_period: int = 12,
    auto: bool = True,
) -> tuple[pd.Series, pd.Series, dict]:
    """One-step-ahead walk-forward backtest for SARIMA, scored with the SAME
    metric helper as the ML models so it can join the bake-off head-to-head.

    Orders are chosen by AIC on the training window (``auto``); the fitted model
    is then extended one actual at a time (no refit) — the standard efficient
    rolling-origin evaluation. Returns ``(predicted, actual, metrics)``.
    """
    from ..models.forecasting import _scaled_metrics  # shared metric (MAE/RMSE/MASE/sMAPE)

    s = _as_monthly_series(series)
    empty = pd.Series(dtype=float)
    if len(s) < test_size + 2 * seasonal_period + 6:
        return empty, empty, {"error": "Not enough history."}

    train = s.iloc[:-test_size]
    if auto and order is None:
        order, seasonal_order, _ = auto_sarima(train, seasonal_period=seasonal_period)
    else:
        order = order or (1, 1, 1)
        seasonal_order = seasonal_order or (1, 1, 1, seasonal_period)

    try:
        res = _fit_sarima(train, order, seasonal_order)
    except Exception as exc:
        return empty, empty, {"error": f"SARIMA fit failed: {exc}"}

    preds, idx = [], []
    for ts in s.index[-test_size:]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            preds.append(float(res.get_forecast(steps=1).predicted_mean.iloc[0]))
            idx.append(ts)
            try:  # extend with the realised value, no parameter refit
                res = res.append(s.loc[[ts]], refit=False)
            except Exception:
                res = _fit_sarima(s.loc[:ts], order, seasonal_order)

    pred_s = pd.Series(preds, index=idx, name="predicted")
    act_s = s.iloc[-test_size:]
    metrics = _scaled_metrics(pred_s, act_s, train)
    metrics["order"] = f"{order}{seasonal_order}"
    return pred_s, act_s, metrics
