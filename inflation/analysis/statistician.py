"""Diagnostics on the inflation time series.

Built on statsmodels. All functions degrade gracefully when the series is too
short for a given test. No UI / plotting dependencies.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import acf, adfuller, kpss, pacf


def _as_monthly_series(values: pd.Series) -> pd.Series:
    """Coerce to a clean monthly-frequency, gap-free float series."""
    s = values.dropna().astype(float)
    s = s[~s.index.duplicated(keep="last")].sort_index()
    if isinstance(s.index, pd.DatetimeIndex):
        s = s.asfreq("MS").interpolate(limit_direction="both")
    return s


def adf_test(values: pd.Series) -> dict:
    """Augmented Dickey-Fuller stationarity test."""
    s = _as_monthly_series(values)
    if len(s) < 12:
        return {"error": "Need at least 12 observations."}
    stat, pvalue, used_lag, nobs, crit, _ = adfuller(s, autolag="AIC")
    return {
        "adf_statistic": round(float(stat), 3),
        "p_value": round(float(pvalue), 4),
        "used_lag": int(used_lag),
        "n_obs": int(nobs),
        "critical_values": {k: round(float(v), 3) for k, v in crit.items()},
        "stationary": bool(pvalue < 0.05),
    }


def kpss_test(values: pd.Series, regression: str = "c") -> dict:
    """KPSS stationarity test.

    Careful: the KPSS *null hypothesis is stationarity* (the opposite of ADF).
    So a **small** p-value means **non**-stationary. ``regression='c'`` tests
    level-stationarity, ``'ct'`` trend-stationarity.
    """
    s = _as_monthly_series(values)
    if len(s) < 12:
        return {"error": "Need at least 12 observations."}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # KPSS warns when p-value is capped
        stat, pvalue, n_lags, crit = kpss(s, regression=regression, nlags="auto")
    return {
        "kpss_statistic": round(float(stat), 3),
        "p_value": round(float(pvalue), 4),
        "n_lags": int(n_lags),
        "critical_values": {k: round(float(v), 3) for k, v in crit.items()},
        "stationary": bool(pvalue >= 0.05),  # fail to reject H0 (stationary)
    }


def stationarity_report(values: pd.Series) -> dict:
    """Combine ADF + KPSS into a single verdict and a recommended order of
    differencing ``d``.

    Cross-tabulation of the two tests (the standard interpretation):
        ADF stationary  & KPSS stationary  -> stationary            (d = 0)
        ADF !stationary & KPSS !stationary -> non-stationary        (d = 1)
        ADF stationary  & KPSS !stationary -> difference-stationary (d = 1)
        ADF !stationary & KPSS stationary  -> trend-stationary      (d = 0, detrend)
    """
    adf = adf_test(values)
    kp = kpss_test(values)
    if "error" in adf or "error" in kp:
        return {"error": adf.get("error") or kp.get("error"), "adf": adf, "kpss": kp}

    adf_stat, kpss_stat = adf["stationary"], kp["stationary"]
    if adf_stat and kpss_stat:
        verdict, d = "stationary", 0
    elif not adf_stat and not kpss_stat:
        verdict, d = "non-stationary", 1
    elif adf_stat and not kpss_stat:
        verdict, d = "difference-stationary", 1
    else:
        verdict, d = "trend-stationary", 0
    return {
        "adf": adf,
        "kpss": kp,
        "verdict": verdict,
        "recommended_d": d,
    }


def ljung_box(resid: pd.Series, lags=(12, 24)) -> pd.DataFrame:
    """Ljung-Box test for residual autocorrelation (white-noise check).

    Null hypothesis: no autocorrelation up to ``lag``. A **large** p-value
    (>= 0.05) means residuals look like white noise -> the model is adequate.
    """
    r = pd.Series(resid).dropna().astype(float)
    lags = [int(l) for l in lags if l < len(r)]
    if len(r) < 8 or not lags:
        return pd.DataFrame(columns=["lag", "stat", "p_value", "white_noise"])
    lb = acorr_ljungbox(r, lags=lags, return_df=True)
    return pd.DataFrame(
        {
            "lag": lags,
            "stat": lb["lb_stat"].round(2).values,
            "p_value": lb["lb_pvalue"].round(4).values,
            "white_noise": (lb["lb_pvalue"] >= 0.05).values,
        }
    )


def stl_decomposition(values: pd.Series, period: int = 12) -> pd.DataFrame:
    """STL trend / seasonal / residual decomposition (monthly => period 12)."""
    s = _as_monthly_series(values)
    if len(s) < 2 * period:
        return pd.DataFrame()
    res = STL(s, period=period, robust=True).fit()
    return pd.DataFrame(
        {
            "observed": s,
            "trend": res.trend,
            "seasonal": res.seasonal,
            "resid": res.resid,
        }
    )


def autocorrelation(values: pd.Series, nlags: int = 24) -> pd.DataFrame:
    """ACF and PACF up to ``nlags`` with ~95% confidence bands."""
    s = _as_monthly_series(values)
    nlags = int(min(nlags, max(1, len(s) // 2 - 1)))
    if len(s) < 8:
        return pd.DataFrame()
    acf_vals = acf(s, nlags=nlags, fft=True)
    pacf_vals = pacf(s, nlags=nlags)
    conf = 1.96 / np.sqrt(len(s))
    return pd.DataFrame(
        {
            "lag": np.arange(len(acf_vals)),
            "acf": acf_vals,
            "pacf": pacf_vals,
            "conf": conf,
        }
    )


def rolling_volatility(values: pd.Series, window: int = 12) -> pd.Series:
    """Rolling std of month-over-month changes (proxy of vol)."""
    s = _as_monthly_series(values)
    return s.diff().rolling(window).std()


def correlation_matrix(wide: pd.DataFrame, on_changes: bool = True) -> pd.DataFrame:
    """Cross-correlation of series (on MoM changes by default)."""
    if wide.empty or wide.shape[1] < 2:
        return pd.DataFrame()
    frame = wide.diff() if on_changes else wide
    return frame.corr()


def summary_stats(values: pd.Series) -> dict:
    s = _as_monthly_series(values)
    if s.empty:
        return {}
    return {
        "mean": round(float(s.mean()), 2),
        "std": round(float(s.std()), 2),
        "min": round(float(s.min()), 2),
        "max": round(float(s.max()), 2),
        "last": round(float(s.iloc[-1]), 2),
        "n_obs": int(s.size),
    }
