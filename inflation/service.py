"""Application service facade — the single entry point for any front-end.

The UI layer (Streamlit, a notebook, a REST API, …) imports **only** this
module. It never touches ``config``, ``ecb_client``, ``data_loader``,
``analysis`` or ``models`` directly. That keeps presentation fully decoupled
from the core: swap Streamlit for anything else and this contract is all you
reimplement against.

Everything here returns plain data (DataFrames, Series, dicts, dataclasses) and
has **no UI / plotting dependencies**.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from . import bloomberg as bbg
from . import config as cfg
from . import data_loader as dl
from . import ecb_client as ecb
from .analysis import data_scientist, ecan, economist, quant, seasonality, statistician
from .analysis.seasonality import SarimaResult, SeasonalAdjustment
from .models.forecasting import ForecastResult

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# Catalog / constants (so the UI need not import ``config``)
# --------------------------------------------------------------------------- #
RATE = cfg.RATE_SUFFIX
INDEX = cfg.INDEX_SUFFIX
HEADLINE_ITEM = cfg.HEADLINE_ITEM
CORE_ITEM = cfg.CORE_ITEM
DECOMPOSITION_ITEMS = cfg.DECOMPOSITION_ITEMS


def reference_areas() -> dict[str, str]:
    return dict(cfg.REF_AREAS)


def components() -> dict[str, str]:
    return dict(cfg.ITEMS)


def measures() -> dict[str, str]:
    return dict(cfg.SUFFIXES)


def target() -> float:
    return cfg.ECB_TARGET


def default_start() -> str:
    return cfg.default_start()


def area_name(code: str) -> str:
    return cfg.area_name(code)


def item_name(code: str) -> str:
    return cfg.item_name(code)


def suffix_name(code: str) -> str:
    return cfg.suffix_name(code)


def data_dir_name() -> str:
    return cfg.DATA_DIR.name


# --------------------------------------------------------------------------- #
# Data access
# --------------------------------------------------------------------------- #
def ensure_storage() -> None:
    dl.ensure_data_dir()


def download(
    area: str,
    item: str,
    suffix: str,
    start: str | None = None,
    end: str | None = None,
) -> dict:
    """Fetch one series from the ECB and persist it. Returns a status record."""
    sid = ecb.series_id(area, item, suffix)
    try:
        path, rows = dl.download_and_save(area, item, suffix, start_period=start, end_period=end)
        status = "saved" if path else "no data"
        return {"series": sid, "status": status, "rows": rows}
    except Exception as exc:  # network / HTTP — surfaced to the caller
        logger.exception("download failed for %s", sid)  # full traceback to the log
        return {"series": sid, "status": f"error: {exc}", "rows": 0}


def inventory() -> pd.DataFrame:
    return dl.available_series()


def saved_files() -> list[Path]:
    return dl.list_saved_files()


def data_signature() -> tuple:
    """A hashable fingerprint of the on-disk data (name + mtime per file).

    Front-ends can key a cache on this: it changes whenever a CSV is added or
    refreshed, so the cache invalidates automatically after a download.
    """
    sig = []
    for p in dl.list_saved_files():
        try:
            sig.append((p.name, p.stat().st_mtime))
        except OSError:
            sig.append((p.name, 0.0))
    return tuple(sig)


def load_measure(suffix: str) -> pd.DataFrame:
    """Tidy frame (with ``label`` column) for one measure (RATE or INDEX)."""
    return dl.load_all(suffix=suffix)


def to_wide(tidy: pd.DataFrame) -> pd.DataFrame:
    return dl.to_wide(tidy)


def fetch_basket_weights(area: str, items: list[str]) -> dict[str, float]:
    return ecb.fetch_weights(area, items)


def fetch_series_raw(area: str, item: str, suffix: str, start: str | None = None) -> pd.DataFrame:
    """Direct fetch without persisting — used by the headless CLI."""
    return ecb.fetch_series(area, item, suffix, start_period=start)


# --------------------------------------------------------------------------- #
# Economist
# --------------------------------------------------------------------------- #
def core_vs_headline(rates: pd.DataFrame, area: str = "U2") -> pd.DataFrame:
    return economist.core_vs_headline(rates, ref_area=area)


def contributions(rates: pd.DataFrame, weights: dict[str, float], area: str = "U2") -> pd.DataFrame:
    return economist.contributions(rates, weights, ref_area=area)


def latest_snapshot(rates: pd.DataFrame, area: str = "U2") -> pd.DataFrame:
    return economist.latest_snapshot(rates, ref_area=area)


def narrative(rates: pd.DataFrame, area: str = "U2") -> list[str]:
    return economist.narrative(rates, ref_area=area)


# --------------------------------------------------------------------------- #
# Statistician
# --------------------------------------------------------------------------- #
def adf_test(series: pd.Series) -> dict:
    return statistician.adf_test(series)


def kpss_test(series: pd.Series) -> dict:
    return statistician.kpss_test(series)


def stationarity_report(series: pd.Series) -> dict:
    return statistician.stationarity_report(series)


def ljung_box(resid: pd.Series, lags=(12, 24)) -> pd.DataFrame:
    return statistician.ljung_box(resid, lags=lags)


def stl_decomposition(series: pd.Series) -> pd.DataFrame:
    return statistician.stl_decomposition(series)


def autocorrelation(series: pd.Series) -> pd.DataFrame:
    return statistician.autocorrelation(series)


def rolling_volatility(series: pd.Series) -> pd.Series:
    return statistician.rolling_volatility(series)


def correlation_matrix(wide: pd.DataFrame) -> pd.DataFrame:
    return statistician.correlation_matrix(wide, on_changes=True)


def summary_stats(series: pd.Series) -> dict:
    return statistician.summary_stats(series)


# --------------------------------------------------------------------------- #
# Seasonality (seasonal pattern, X-13ARIMA-SEATS, SARIMA)
# --------------------------------------------------------------------------- #
def seasonal_pattern(series: pd.Series) -> pd.DataFrame:
    return seasonality.seasonal_pattern(series)


def seasonal_strength(series: pd.Series) -> float | None:
    return seasonality.seasonal_strength(series)


def x13_available() -> bool:
    return seasonality.x13_available()


def x13_adjustment(series: pd.Series) -> SeasonalAdjustment:
    return seasonality.x13_adjustment(series)


def auto_sarima(series: pd.Series, seasonal_period: int = 12) -> tuple:
    return seasonality.auto_sarima(series, seasonal_period=seasonal_period)


def sarima_backtest(series: pd.Series, test_size: int = 12, auto: bool = True):
    return seasonality.sarima_backtest(series, test_size=test_size, auto=auto)


def sarima_forecast(
    series: pd.Series,
    order: tuple = (1, 1, 1),
    seasonal_order: tuple = (1, 1, 1, 12),
    horizon: int = 12,
    holdout: int = 12,
    auto: bool = False,
) -> SarimaResult:
    return seasonality.sarima_forecast(series, order=order, seasonal_order=seasonal_order,
                                       horizon=horizon, holdout=holdout, auto=auto)


# --------------------------------------------------------------------------- #
# Data scientist / forecasting
# --------------------------------------------------------------------------- #
def forecast_models() -> list[str]:
    return list(data_scientist.MODELS)


def run_forecast(
    series: pd.Series,
    model_name: str,
    horizon: int = 12,
    lags: list[int] | None = None,
    test_size: int = 12,
) -> ForecastResult:
    return data_scientist.run_forecast(series, model_name, horizon=horizon, lags=lags, test_size=test_size)


def compare_models(series: pd.Series, lags: list[int] | None = None, test_size: int = 12) -> pd.DataFrame:
    return data_scientist.compare_models(series, lags=lags, test_size=test_size)


# --------------------------------------------------------------------------- #
# Quant — zero-coupon inflation swaps
# --------------------------------------------------------------------------- #
SWAP_TENORS = quant.STANDARD_TENORS

# A plausible EUR ZC inflation swap curve (HICP ex-tobacco), rates in percent —
# used as the editable default when no Bloomberg terminal is connected.
_DEFAULT_ZC_RATES = [2.10, 2.00, 2.05, 2.10, 2.15, 2.25, 2.35, 2.45, 2.50, 2.50]


def default_zc_curve() -> pd.Series:
    """Editable sample EUR ZC inflation swap curve (fractions)."""
    return quant.build_zc_curve(quant.STANDARD_TENORS, _DEFAULT_ZC_RATES)


def build_zc_curve(tenors, rates) -> pd.Series:
    return quant.build_zc_curve(tenors, rates)


def price_zc_swap(curve: pd.Series, maturity: float, fixed_rate: float,
                  notional: float = 1_000_000.0, discount_rate: float = 0.0,
                  receive_inflation: bool = True, base_index: float | None = None) -> dict:
    return quant.price_zc_swap(curve, maturity, fixed_rate, notional=notional,
                               discount_rate=discount_rate,
                               receive_inflation=receive_inflation, base_index=base_index)


def zc_curve_table(curve: pd.Series) -> pd.DataFrame:
    return quant.curve_table(curve)


def zc_forward_curve(curve: pd.Series) -> pd.DataFrame:
    return quant.forward_curve(curve)


def zc_projected_index_path(curve: pd.Series, maturity: float, base_index: float = 100.0) -> pd.DataFrame:
    return quant.projected_index_path(curve, maturity, base_index=base_index)


def latest_hicp_index(area: str = "U2") -> dict:
    """Latest euro-area headline HICP **index level** (for projecting the swap
    curve onto a level path). Falls back to 100 if no index data is downloaded."""
    idx = dl.load_all(suffix=cfg.INDEX_SUFFIX)
    if not idx.empty:
        sub = idx[(idx["ref_area"] == area) & (idx["item"] == cfg.HEADLINE_ITEM)]
        if not sub.empty:
            last = sub.sort_values("date").iloc[-1]
            return {"date": last["date"], "value": float(last["value"])}
    return {"date": None, "value": 100.0}


# --------------------------------------------------------------------------- #
# Bloomberg market data (live; degrades gracefully when unavailable)
# --------------------------------------------------------------------------- #
def bloomberg_client() -> bbg.BloombergClient:
    return bbg.BloombergClient()


def bloomberg_available() -> bool:
    return bbg.BloombergClient().available


def bloomberg_zc_curve() -> tuple[pd.Series, str]:
    """Try to fetch the live EUR ZC inflation curve from Bloomberg.

    Returns ``(curve, message)``. On any failure the curve is empty and the
    message explains why, so the UI can fall back to the editable default.
    """
    client = bbg.BloombergClient()
    if not client.available:
        return pd.Series(dtype=float), "Bloomberg not available — using the editable sample curve."
    try:
        curve_pct = client.zc_inflation_curve()
        return quant.build_zc_curve(curve_pct.index, curve_pct.values), "Live EUR ZC inflation curve from Bloomberg."
    except Exception as exc:  # pragma: no cover - needs a terminal
        return pd.Series(dtype=float), f"Bloomberg request failed: {exc}"


# --------------------------------------------------------------------------- #
# HICP components & weights (ECAN-style breakdown)
# --------------------------------------------------------------------------- #
COICOP_ITEMS = cfg.COICOP_ITEMS
ECONOMIC_ITEMS = cfg.ECONOMIC_ITEMS
ALL_HICP_ITEMS = cfg.ALL_HICP_ITEMS


def download_weights(area: str) -> dict:
    """Fetch every HICP component weight for an area from the ECB and persist it.

    Returns a status record {area, weights, status}.
    """
    try:
        weights = ecb.fetch_weights(area, cfg.ALL_HICP_ITEMS)
        if weights:
            dl.save_weights(area, weights)
        return {"area": area, "weights": len(weights),
                "status": "saved" if weights else "no weights"}
    except Exception as exc:
        logger.exception("weight download failed for %s", area)
        return {"area": area, "weights": 0, "status": f"error: {exc}"}


def download_all_components(area: str, start: str | None = None) -> list[dict]:
    """Download every HICP component (rate + index level) for an area, plus the
    full basket-weight set. Returns a list of per-series status records."""
    records = []
    for item in cfg.ALL_HICP_ITEMS:
        for suffix in (cfg.RATE_SUFFIX, cfg.INDEX_SUFFIX):
            records.append(download(area, item, suffix, start=start))
    w = download_weights(area)
    records.append({"series": f"weights[{area}]", "status": w["status"], "rows": w["weights"]})
    return records


def load_weights(area: str) -> dict[str, float]:
    return dl.load_weights(area)


def hicp_breakdown(area: str = "U2", scheme: str = "coicop") -> tuple[pd.DataFrame, dict]:
    """ECAN-style breakdown: component weights x annual rates -> contributions.

    ``scheme`` is 'coicop' (12 divisions) or 'economic' (energy/food/NEIG/services).
    Returns (table, reconciliation) where reconciliation compares the summed
    contributions with the published headline rate.
    """
    items = list(cfg.COICOP_ITEMS) if scheme == "coicop" else list(cfg.ECONOMIC_ITEMS)
    rates = dl.load_all(suffix=cfg.RATE_SUFFIX)
    weights = dl.load_weights(area)
    table = ecan.breakdown(rates, weights, ref_area=area, items=items)
    rec = ecan.reconciliation(rates, table, ref_area=area)
    return table, rec
