"""Quant agent — pricing of euro-area zero-coupon (ZC) inflation swaps.

Pure functions, no UI / no plotting dependencies.

A zero-coupon inflation swap (ZCIS) on a reference index ``I`` with start
``t0``, maturity ``T`` years, fixed rate ``K`` and notional ``N`` exchanges, at
``T`` only:

* inflation (floating) leg:  ``N * (I(T)/I(t0) - 1)``
* fixed leg:                 ``N * ((1+K)^T - 1)``

The market quotes the *breakeven* / ZC swap rate ``b(T)`` such that the fair
fixed rate at inception equals ``b(T)`` — equivalently the risk-neutral expected
index ratio is ``E[I(T)]/I(t0) = (1+b(T))^T``. Standard market convention
(ignoring seasonality and convexity) then gives, for an inflation receiver:

    NPV = N * P(0,T) * [ (1+b(T))^T - (1+K)^T ]

with ``P(0,T)`` a nominal discount factor.

Curve interpolation is done in *cumulative index-ratio* space (log-linear),
which is arbitrage-consistent: the projected index level is interpolated, not
the annualised rate.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Standard quoted tenors for EUR ZC inflation swaps (HICP ex-tobacco).
STANDARD_TENORS = [1, 2, 3, 4, 5, 7, 10, 15, 20, 30]


def build_zc_curve(tenors, rates) -> pd.Series:
    """Build a clean ZC-swap curve: index = maturity (years), value = rate (fraction).

    ``rates`` may be given in percent or fraction; values with |x| > 1 are taken
    as percent and divided by 100. Duplicates and NaNs are dropped.
    """
    s = pd.Series(
        {float(t): float(r) for t, r in zip(tenors, rates) if pd.notna(t) and pd.notna(r)}
    ).sort_index()
    if not s.empty and s.abs().max() > 1.0:  # looks like percent
        s = s / 100.0
    return s


def interp_rate(curve: pd.Series, maturity: float) -> float:
    """Interpolate the ZC swap rate at ``maturity`` (years).

    Interpolation is log-linear on the cumulative index ratio R(T) = (1+b)^T,
    i.e. linear in ``T * log(1+b)``; the rate is backed out as R^(1/T) - 1.
    Flat extrapolation (in rate) outside the quoted range.
    """
    if curve.empty:
        return float("nan")
    Ts = curve.index.to_numpy(dtype=float)
    bs = curve.to_numpy(dtype=float)
    T = float(maturity)
    if T <= Ts[0]:
        return float(bs[0])
    if T >= Ts[-1]:
        return float(bs[-1])
    log_ratio = Ts * np.log1p(bs)            # log R(T) at the nodes
    lr = float(np.interp(T, Ts, log_ratio))  # interpolate cumulative log-return
    ratio = np.exp(lr)
    return float(ratio ** (1.0 / T) - 1.0)


def projected_ratio(curve: pd.Series, maturity: float) -> float:
    """Risk-neutral projected index ratio I(T)/I(t0) = (1+b(T))^T."""
    b = interp_rate(curve, maturity)
    return float((1.0 + b) ** float(maturity))


def forward_inflation(curve: pd.Series, t1: float, t2: float) -> float:
    """Annualised forward inflation between t1 and t2 (years), t2 > t1."""
    if t2 <= t1:
        return float("nan")
    r1 = projected_ratio(curve, t1) if t1 > 0 else 1.0
    r2 = projected_ratio(curve, t2)
    return float((r2 / r1) ** (1.0 / (t2 - t1)) - 1.0)


def discount_factor(rate: float, maturity: float) -> float:
    """Annually-compounded nominal discount factor P(0,T) = (1+r)^(-T)."""
    return float((1.0 + float(rate)) ** (-float(maturity)))


def price_zc_swap(
    curve: pd.Series,
    maturity: float,
    fixed_rate: float,
    notional: float = 1_000_000.0,
    discount_rate: float = 0.0,
    receive_inflation: bool = True,
    base_index: float | None = None,
) -> dict:
    """Price a single ZC inflation swap against the quoted curve.

    ``fixed_rate``/``discount_rate`` are fractions (e.g. 0.022). Returns a dict
    with the fair rate, leg ratios, discount factor, NPV and (optionally) the
    projected index level given a base index.
    """
    b = interp_rate(curve, maturity)
    proj = (1.0 + b) ** maturity
    fixed = (1.0 + fixed_rate) ** maturity
    df = discount_factor(discount_rate, maturity)
    side = 1.0 if receive_inflation else -1.0
    npv = side * notional * df * (proj - fixed)
    out = {
        "maturity": float(maturity),
        "fair_rate": float(b),
        "fixed_rate": float(fixed_rate),
        "projected_ratio": float(proj),
        "fixed_ratio": float(fixed),
        "discount_factor": float(df),
        "notional": float(notional),
        "receive_inflation": bool(receive_inflation),
        "npv": float(npv),
        # NPV change for +1bp on the breakeven (inflation DV01-style sensitivity).
        "pv01": float(side * notional * df * maturity * (1.0 + b) ** (maturity - 1) * 1e-4),
    }
    if base_index is not None:
        out["base_index"] = float(base_index)
        out["projected_index"] = float(base_index * proj)
    return out


def curve_table(curve: pd.Series) -> pd.DataFrame:
    """Per-tenor view: ZC rate, projected ratio, projected index level and the
    1-year forward inflation ending at that tenor."""
    if curve.empty:
        return pd.DataFrame(columns=["Tenor (y)", "ZC rate (%)", "Projected ratio",
                                     "1y fwd inflation (%)"])
    rows = []
    for T in curve.index:
        fwd = forward_inflation(curve, max(0.0, T - 1.0), T)
        rows.append({
            "Tenor (y)": int(T) if float(T).is_integer() else T,
            "ZC rate (%)": round(curve.loc[T] * 100, 3),
            "Projected ratio": round(projected_ratio(curve, T), 4),
            "1y fwd inflation (%)": round(fwd * 100, 3),
        })
    return pd.DataFrame(rows)


def projected_index_path(curve: pd.Series, maturity: float, base_index: float = 100.0,
                         step: float = 1.0) -> pd.DataFrame:
    """Projected index level path I(t) = base * (1+b(t))^t for t up to maturity."""
    ts = np.arange(step, float(maturity) + 1e-9, step)
    rows = [{"t": float(t), "projected_index": base_index * projected_ratio(curve, t)} for t in ts]
    return pd.DataFrame(rows)


def forward_curve(curve: pd.Series) -> pd.DataFrame:
    """1-year forward inflation curve f(t-1,t) across the quoted tenors."""
    if curve.empty:
        return pd.DataFrame(columns=["t", "forward"])
    rows = [{"t": float(T), "forward": forward_inflation(curve, max(0.0, T - 1.0), T)}
            for T in curve.index]
    return pd.DataFrame(rows)
