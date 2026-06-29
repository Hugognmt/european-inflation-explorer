"""Thin client for the ECB Data Portal (SDMX) REST API.

Docs: https://data.ecb.europa.eu/help/api/overview
Endpoint: https://data-api.ecb.europa.eu/service/data/{flowRef}/{key}
"""

from __future__ import annotations

import io
import logging

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import config as cfg

logger = logging.getLogger(__name__)

TIDY_COLUMNS = ["date", "value", "ref_area", "item", "suffix", "freq", "series"]

_SESSION: requests.Session | None = None


def _session() -> requests.Session:
    """A shared session with automatic retries + exponential backoff.

    Transient failures (429 / 5xx) are retried up to 3 times with backoff; this
    makes the app resilient to brief ECB hiccups without hanging on hard errors.
    """
    global _SESSION
    if _SESSION is None:
        retry = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            raise_on_status=False,
        )
        s = requests.Session()
        adapter = HTTPAdapter(max_retries=retry)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        _SESSION = s
    return _SESSION


def build_key(ref_area: str, item: str, suffix: str, freq: str = "M") -> str:
    """Assemble an ICP series key, e.g. M.U2.N.000000.4.ANR."""
    return f"{freq}.{ref_area}.{cfg.ADJUSTMENT}.{item}.{cfg.STO}.{suffix}"


def series_id(ref_area: str, item: str, suffix: str, freq: str = "M") -> str:
    """Full series identifier including the flow, e.g. ICP.M.U2.N.000000.4.ANR."""
    return f"{cfg.FLOW}.{build_key(ref_area, item, suffix, freq)}"


def fetch_series(
    ref_area: str,
    item: str,
    suffix: str,
    freq: str = "M",
    start_period: str | None = None,
    end_period: str | None = None,
    timeout: int = 30,
) -> pd.DataFrame:
    """Fetch one ICP series from the ECB and return a tidy DataFrame.

    Columns: date, value, ref_area, item, suffix, freq, series.
    Returns an empty (typed) frame when the ECB has no data for the key.
    """
    key = build_key(ref_area, item, suffix, freq)
    url = f"{cfg.BASE_URL}/{cfg.FLOW}/{key}"

    params = {"format": "csvdata"}
    if start_period:
        params["startPeriod"] = start_period
    if end_period:
        params["endPeriod"] = end_period

    logger.debug("GET %s params=%s", url, params)
    resp = _session().get(url, params=params, timeout=timeout)
    if resp.status_code == 404:
        logger.info("ECB returned 404 (no data) for %s", key)
        return pd.DataFrame(columns=TIDY_COLUMNS)
    if not resp.ok:
        logger.warning("ECB request failed (%s) for %s", resp.status_code, key)
    resp.raise_for_status()

    raw = pd.read_csv(io.StringIO(resp.text))
    if raw.empty or "TIME_PERIOD" not in raw.columns:
        return pd.DataFrame(columns=TIDY_COLUMNS)

    out = pd.DataFrame(
        {
            "date": pd.to_datetime(raw["TIME_PERIOD"], errors="coerce"),
            "value": pd.to_numeric(raw["OBS_VALUE"], errors="coerce"),
        }
    )
    out["ref_area"] = ref_area
    out["item"] = item
    out["suffix"] = suffix
    out["freq"] = freq
    out["series"] = series_id(ref_area, item, suffix, freq)
    return (
        out.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    )


def fetch_weights(ref_area: str, items: list[str], timeout: int = 30) -> dict[str, float]:
    """Fetch the latest annual HICP basket weights (per mille) for items.

    Weights come from the ICP weight series (suffix INW, annual frequency) and
    are returned as a fraction of 1 (e.g. 0.097 for energy).  Missing weights
    are simply omitted from the result.
    """
    weights: dict[str, float] = {}
    for item in items:
        try:
            df = fetch_series(ref_area, item, cfg.WEIGHT_SUFFIX, freq="A", timeout=timeout)
        except requests.RequestException:
            continue
        if not df.empty:
            weights[item] = float(df["value"].iloc[-1]) / 1000.0
    return weights
