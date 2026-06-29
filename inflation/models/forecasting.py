"""Machine-learning forecasting for monthly inflation series.

Design
------
* A single series (annual rate or index level) is turned into a *supervised*
  table of lagged features + calendar dummies (:func:`build_supervised`).
* Any scikit-learn regressor in :data:`MODELS` can be trained on it.
* :func:`backtest` runs an expanding-window walk-forward evaluation.
* :func:`forecast` fits on the full history and projects ``horizon`` months
  ahead **recursively** (each prediction feeds the next step's lags).

The feature matrix is identical for backtest and forecast, so backtest error
is an honest estimate of forecast error.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error

class _LagBaseline:
    """A trivial, sklearn-compatible baseline that predicts a chosen lag column.

    Used for the *naive* (last value = ``lag_1``) and *seasonal-naive*
    (value 12 months ago = ``lag_12``) reference forecasts in the bake-off. If
    the requested column is absent (user dropped that lag) it falls back, then
    to the training mean — so it never errors.
    """

    def __init__(self, col: str, fallback: str = "lag_1"):
        self.col = col
        self.fallback = fallback

    def fit(self, X: pd.DataFrame, y=None):
        self._use = self.col if self.col in X.columns else (
            self.fallback if self.fallback in X.columns else None)
        self._const = float(np.asarray(y).mean()) if y is not None and len(y) else 0.0
        return self

    def predict(self, X: pd.DataFrame):
        if self._use is not None:
            return X[self._use].to_numpy()
        return np.full(len(X), self._const)


# Model registry: name -> zero-arg factory. Add models here and they appear
# everywhere (UI dropdown, CLI) automatically.
MODELS: dict[str, callable] = {
    "Ridge regression": lambda: Ridge(alpha=1.0),
    "Linear regression": lambda: LinearRegression(),
    "Random Forest": lambda: RandomForestRegressor(
        n_estimators=300, max_depth=None, min_samples_leaf=2, random_state=0, n_jobs=-1
    ),
    "Gradient Boosting": lambda: GradientBoostingRegressor(random_state=0),
    "Seasonal naive": lambda: _LagBaseline("lag_12", "lag_1"),
    "Naive (last value)": lambda: _LagBaseline("lag_1", "lag_1"),
}

DEFAULT_LAGS = [1, 2, 3, 6, 12]
SEASONAL_PERIOD = 12


def _scaled_metrics(pred: pd.Series, actual: pd.Series, train_y: pd.Series) -> dict:
    """MAE / RMSE / MASE / sMAPE for a set of predictions vs actuals.

    MASE scales the MAE by the in-sample seasonal-naive MAE (mean |y_t - y_{t-12}|
    on the training history). MASE < 1 ⇒ better than seasonal-naive.
    """
    mae = float(mean_absolute_error(actual, pred))
    rmse = float(np.sqrt(mean_squared_error(actual, pred)))
    # Seasonal-naive scaling denominator from the training history.
    diffs = train_y.diff(SEASONAL_PERIOD).abs().dropna()
    if diffs.empty:
        diffs = train_y.diff().abs().dropna()
    denom = float(diffs.mean()) if not diffs.empty else float("nan")
    mase = round(mae / denom, 3) if denom and denom > 0 else float("nan")
    denom_smape = (pred.abs() + actual.abs()).to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        smape_terms = np.where(denom_smape == 0, 0.0,
                               2 * np.abs(pred.to_numpy() - actual.to_numpy()) / denom_smape)
    smape = round(float(np.mean(smape_terms) * 100), 2)
    return {"MAE": round(mae, 3), "RMSE": round(rmse, 3), "MASE": mase, "sMAPE": smape}


def _clean_monthly(series: pd.Series) -> pd.Series:
    s = series.dropna().astype(float)
    s = s[~s.index.duplicated(keep="last")].sort_index()
    if isinstance(s.index, pd.DatetimeIndex):
        s = s.asfreq("MS").interpolate(limit_direction="both")
    return s


def build_supervised(
    series: pd.Series, lags: list[int] | None = None, add_month_dummies: bool = True
) -> tuple[pd.DataFrame, pd.Series]:
    """Turn a monthly series into (X, y) with lag features + month dummies."""
    lags = lags or DEFAULT_LAGS
    s = _clean_monthly(series)
    df = pd.DataFrame({"y": s})
    for lag in lags:
        df[f"lag_{lag}"] = s.shift(lag)
    df["mom_1"] = s.diff(1)
    df["roll_3"] = s.shift(1).rolling(3).mean()
    if add_month_dummies and isinstance(s.index, pd.DatetimeIndex):
        month = s.index.month
        for m in range(2, 13):  # drop month 1 as baseline
            df[f"m_{m}"] = (month == m).astype(float)
    df = df.dropna()
    y = df.pop("y")
    return df, y


@dataclass
class ForecastResult:
    model_name: str
    history: pd.Series  # cleaned input series
    forecast: pd.Series  # future predictions, future-dated index
    backtest_pred: pd.Series = field(default_factory=pd.Series)  # in-sample-walk preds
    backtest_actual: pd.Series = field(default_factory=pd.Series)
    metrics: dict = field(default_factory=dict)
    feature_importance: pd.Series = field(default_factory=pd.Series)
    ci_lower: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    ci_upper: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))


def backtest(
    series: pd.Series,
    model_name: str,
    lags: list[int] | None = None,
    test_size: int = 12,
) -> tuple[pd.Series, pd.Series, dict]:
    """Expanding-window walk-forward backtest over the last ``test_size`` months.

    Returns (predicted, actual, metrics) aligned on the test dates.
    """
    X, y = build_supervised(series, lags)
    if len(y) <= test_size + 6:
        return pd.Series(dtype=float), pd.Series(dtype=float), {"error": "Not enough history."}

    preds, actuals, idx = [], [], []
    start = len(y) - test_size
    for i in range(start, len(y)):
        model = MODELS[model_name]()
        model.fit(X.iloc[:i], y.iloc[:i])
        preds.append(float(model.predict(X.iloc[[i]])[0]))
        actuals.append(float(y.iloc[i]))
        idx.append(y.index[i])

    pred_s = pd.Series(preds, index=idx, name="predicted")
    act_s = pd.Series(actuals, index=idx, name="actual")
    metrics = _scaled_metrics(pred_s, act_s, y.iloc[:start])
    metrics["test_months"] = test_size
    return pred_s, act_s, metrics


def forecast(
    series: pd.Series,
    model_name: str,
    horizon: int = 12,
    lags: list[int] | None = None,
    test_size: int = 12,
) -> ForecastResult:
    """Fit on full history, project ``horizon`` months ahead recursively."""
    lags = lags or DEFAULT_LAGS
    s = _clean_monthly(series)
    X, y = build_supervised(s, lags)

    model = MODELS[model_name]()
    model.fit(X, y)

    # Recursive multi-step projection.
    working = s.copy()
    future_idx = pd.date_range(s.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    preds = []
    for ts in future_idx:
        feat = {}
        for lag in lags:
            feat[f"lag_{lag}"] = working.iloc[-lag]
        feat["mom_1"] = working.iloc[-1] - working.iloc[-2]
        feat["roll_3"] = working.iloc[-3:].mean()
        for m in range(2, 13):
            feat[f"m_{m}"] = 1.0 if ts.month == m else 0.0
        x_row = pd.DataFrame([feat])[X.columns]
        yhat = float(model.predict(x_row)[0])
        preds.append(yhat)
        working.loc[ts] = yhat

    fc = pd.Series(preds, index=future_idx, name="forecast")

    pred_s, act_s, metrics = backtest(s, model_name, lags, test_size)

    # Empirical prediction interval from the walk-forward residuals. The band
    # widens with the horizon as sqrt(step) (random-walk-of-errors assumption).
    ci_lower = pd.Series(dtype=float)
    ci_upper = pd.Series(dtype=float)
    if not pred_s.empty:
        sigma = float((act_s - pred_s).std(ddof=1))
        if np.isfinite(sigma) and sigma > 0:
            steps = np.sqrt(np.arange(1, horizon + 1))
            half = 1.96 * sigma * steps
            ci_lower = pd.Series(fc.to_numpy() - half, index=future_idx, name="ci_lower")
            ci_upper = pd.Series(fc.to_numpy() + half, index=future_idx, name="ci_upper")

    importance = pd.Series(dtype=float)
    if hasattr(model, "feature_importances_"):
        importance = pd.Series(model.feature_importances_, index=X.columns).sort_values(ascending=False)
    elif hasattr(model, "coef_"):
        importance = pd.Series(np.abs(model.coef_), index=X.columns).sort_values(ascending=False)

    return ForecastResult(
        model_name=model_name,
        history=s,
        forecast=fc,
        backtest_pred=pred_s,
        backtest_actual=act_s,
        metrics=metrics,
        feature_importance=importance,
        ci_lower=ci_lower,
        ci_upper=ci_upper,
    )
