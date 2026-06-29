"""On-disk persistence and panel builders.

Series are stored one-per-CSV under ``data/`` named after their ECB series id,
e.g. ``ICP.M.U2.N.000000.4.ANR.csv``.  This module turns those files into the
tidy / wide frames the analytics layer expects.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import config as cfg
from . import ecb_client as ecb


def ensure_data_dir() -> Path:
    cfg.DATA_DIR.mkdir(parents=True, exist_ok=True)
    return cfg.DATA_DIR


def csv_path(ref_area: str, item: str, suffix: str, freq: str = "M") -> Path:
    return cfg.DATA_DIR / f"{ecb.series_id(ref_area, item, suffix, freq)}.csv"


def list_saved_files() -> list[Path]:
    if not cfg.DATA_DIR.exists():
        return []
    return sorted(cfg.DATA_DIR.glob(f"{cfg.FLOW}.*.csv"))


def save_series(df: pd.DataFrame, ref_area: str, item: str, suffix: str, freq: str = "M") -> Path:
    ensure_data_dir()
    path = csv_path(ref_area, item, suffix, freq)
    df.to_csv(path, index=False)
    return path


def download_and_save(
    ref_area: str,
    item: str,
    suffix: str,
    start_period: str | None = None,
    end_period: str | None = None,
) -> tuple[Path | None, int]:
    """Fetch one series from the ECB and persist it. Returns (path, n_rows)."""
    df = ecb.fetch_series(
        ref_area=ref_area,
        item=item,
        suffix=suffix,
        start_period=start_period,
        end_period=end_period,
    )
    if df.empty:
        return None, 0
    return save_series(df, ref_area, item, suffix), len(df)


# Code columns must stay strings: e.g. the headline item "000000" would
# otherwise be parsed as the integer 0, breaking labels and `item == "000000"`.
_CODE_DTYPES = {"ref_area": "string", "item": "string", "suffix": "string",
                "freq": "string", "series": "string"}


def load_series_file(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["date"], dtype=_CODE_DTYPES)
    return df.sort_values("date").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# HICP basket weights (one small CSV per reference area)
# --------------------------------------------------------------------------- #
def weights_path(ref_area: str) -> Path:
    return cfg.DATA_DIR / f"HICP_weights_{ref_area}.csv"


def save_weights(ref_area: str, weights: dict[str, float]) -> Path:
    """Persist {item_code: weight_fraction} for an area as a small CSV."""
    ensure_data_dir()
    df = pd.DataFrame(
        [{"ref_area": ref_area, "item": k, "weight": v} for k, v in weights.items()]
    )
    path = weights_path(ref_area)
    df.to_csv(path, index=False)
    return path


def load_weights(ref_area: str) -> dict[str, float]:
    """Read saved basket weights for an area ({item_code: fraction}); {} if none."""
    path = weights_path(ref_area)
    if not path.exists():
        return {}
    df = pd.read_csv(path, dtype={"ref_area": "string", "item": "string"})
    return {str(r.item): float(r.weight) for r in df.itertuples()}


def load_all(suffix: str | None = None) -> pd.DataFrame:
    """Load every saved CSV into one tidy frame, with a ``label`` column.

    Optionally restrict to a single measure (e.g. only annual rates).
    """
    files = list_saved_files()
    frames = [load_series_file(p) for p in files]
    frames = [f for f in frames if not f.empty]
    if not frames:
        return pd.DataFrame(columns=ecb.TIDY_COLUMNS + ["label"])
    data = pd.concat(frames, ignore_index=True)
    if suffix is not None:
        data = data[data["suffix"] == suffix]
    data["label"] = [cfg.pretty_label(a, i) for a, i in zip(data["ref_area"], data["item"])]
    return data.sort_values(["label", "date"]).reset_index(drop=True)


def to_wide(tidy: pd.DataFrame, value_col: str = "value", index: str = "date", columns: str = "label") -> pd.DataFrame:
    """Pivot a tidy frame to date x series matrix (one column per label)."""
    if tidy.empty:
        return pd.DataFrame()
    wide = tidy.pivot_table(index=index, columns=columns, values=value_col, aggfunc="last")
    return wide.sort_index()


def available_series(suffix: str | None = None) -> pd.DataFrame:
    """A small inventory of what's on disk: label, area, item, suffix, span."""
    data = load_all(suffix=suffix)
    if data.empty:
        return pd.DataFrame(columns=["label", "ref_area", "item", "suffix", "start", "end", "n"])
    g = data.groupby(["label", "ref_area", "item", "suffix"], as_index=False).agg(
        start=("date", "min"), end=("date", "max"), n=("value", "size")
    )
    return g.sort_values("label").reset_index(drop=True)
