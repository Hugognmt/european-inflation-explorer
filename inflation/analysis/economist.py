"""Decomposition and narrative of the inflation print.

Pure functions operating on tidy / wide frames produced by ``data_loader``.
No UI / plotting dependencies.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .. import config as cfg


def core_vs_headline(tidy_rates: pd.DataFrame, ref_area: str = "U2") -> pd.DataFrame:
    """Return a date-indexed frame with headline, core and their gap (pp).

    Expects annual-rate (ANR) observations. Missing series -> empty frame.
    """
    sub = tidy_rates[tidy_rates["ref_area"] == ref_area]
    head = sub[sub["item"] == cfg.HEADLINE_ITEM].set_index("date")["value"]
    core = sub[sub["item"] == cfg.CORE_ITEM].set_index("date")["value"]
    if head.empty or core.empty:
        return pd.DataFrame()
    out = pd.DataFrame({"headline": head, "core": core}).dropna()
    out["gap_headline_minus_core"] = out["headline"] - out["core"]
    return out


def contributions(
    tidy_rates: pd.DataFrame,
    weights: dict[str, float],
    ref_area: str = "U2",
) -> pd.DataFrame:
    """Approximate each component's contribution to headline (percentage points).

    contribution_i(t) ≈ weight_i * annual_rate_i(t).  ``weights`` is keyed by
    ICP_ITEM code and expressed as a fraction of 1 (see ``ecb_client.fetch_weights``).
    """
    sub = tidy_rates[tidy_rates["ref_area"] == ref_area]
    cols = {}
    for item, w in weights.items():
        s = sub[sub["item"] == item].set_index("date")["value"]
        if not s.empty:
            cols[cfg.item_name(item)] = s * w
    if not cols:
        return pd.DataFrame()
    out = pd.DataFrame(cols).dropna(how="all")
    out["Total (sum of parts)"] = out.sum(axis=1)
    return out.sort_index()


def latest_snapshot(tidy_rates: pd.DataFrame, ref_area: str = "U2") -> pd.DataFrame:
    """Latest annual rate per component, with 1- and 12-month changes."""
    sub = tidy_rates[tidy_rates["ref_area"] == ref_area].sort_values("date")
    rows = []
    for item in [cfg.HEADLINE_ITEM, cfg.CORE_ITEM, *cfg.DECOMPOSITION_ITEMS]:
        s = sub[sub["item"] == item].set_index("date")["value"]
        if s.empty:
            continue
        latest = s.iloc[-1]
        mom = latest - s.iloc[-2] if len(s) >= 2 else np.nan
        yoy = latest - s.iloc[-13] if len(s) >= 13 else np.nan
        rows.append(
            {
                "Component": cfg.item_name(item),
                "As of": s.index[-1].strftime("%b %Y"),
                "Annual rate (%)": round(latest, 2),
                "Δ 1m (pp)": round(mom, 2) if pd.notna(mom) else np.nan,
                "Δ 12m (pp)": round(yoy, 2) if pd.notna(yoy) else np.nan,
            }
        )
    return pd.DataFrame(rows)


def narrative(tidy_rates: pd.DataFrame, ref_area: str = "U2") -> list[str]:
    """A short, data-driven read of the current inflation dynamic."""
    cvh = core_vs_headline(tidy_rates, ref_area)
    notes: list[str] = []
    area = cfg.area_name(ref_area)
    if cvh.empty:
        return [
            f"Need both headline and core (ex energy & food) annual rates for "
            f"{area} to build the narrative — download them in the Data Loader."
        ]

    last = cvh.iloc[-1]
    when = cvh.index[-1].strftime("%b %Y")
    gap = last["gap_headline_minus_core"]
    notes.append(
        f"**{area}, {when}:** headline {last['headline']:.1f}% vs core "
        f"{last['core']:.1f}% — gap of {gap:+.1f}pp."
    )
    vs_target = last["headline"] - cfg.ECB_TARGET
    notes.append(
        f"Headline is {abs(vs_target):.1f}pp "
        f"{'above' if vs_target > 0 else 'below'} the ECB's {cfg.ECB_TARGET:.0f}% target."
    )
    if gap > 0.2:
        notes.append(
            "Headline sits **above** core → volatile components (energy/food) are "
            "pushing the print up; watch for mean-reversion as base effects roll off."
        )
    elif gap < -0.2:
        notes.append(
            "Headline sits **below** core → energy/food are a drag while underlying "
            "(sticky) inflation runs hotter; core is the cleaner signal for the ECB."
        )
    else:
        notes.append("Headline and core are roughly aligned → the print is broad-based.")

    if len(cvh) >= 4:
        core_3m = cvh["core"].iloc[-1] - cvh["core"].iloc[-4]
        trend = "rising" if core_3m > 0.1 else "falling" if core_3m < -0.1 else "flat"
        notes.append(f"Core momentum over the last 3 months is **{trend}** ({core_3m:+.1f}pp).")
    return notes
