"""ECAN-style HICP component breakdown.

Replicates the kind of inflation "contribution" screen traders use: every
component of the index with its basket weight, its annual rate of change and its
contribution to headline (weight x rate). Pure functions, no UI dependency.
"""

from __future__ import annotations

import pandas as pd

from .. import config as cfg


def breakdown(
    rates_tidy: pd.DataFrame,
    weights: dict[str, float],
    ref_area: str = "U2",
    items: list[str] | None = None,
) -> pd.DataFrame:
    """Build the component breakdown table for one area.

    ``rates_tidy`` is the annual-rate tidy frame; ``weights`` maps item code to a
    fraction of one. Returns one row per component that has both a rate and a
    weight, sorted by weight, with columns:
    Component, code, Weight (%), Annual rate (%), Contribution (pp), As of.
    """
    items = items or list(cfg.COICOP_ITEMS)
    sub = rates_tidy[rates_tidy["ref_area"] == ref_area].sort_values("date")
    rows = []
    for item in items:
        w = weights.get(item)
        s = sub[sub["item"] == item]
        if w is None or s.empty:
            continue
        rate = float(s["value"].iloc[-1])
        rows.append({
            "Component": cfg.item_name(item),
            "code": item,
            "Weight (%)": round(w * 100, 2),
            "Annual rate (%)": round(rate, 2),
            "Contribution (pp)": round(w * rate, 3),
            "As of": s["date"].iloc[-1].strftime("%b %Y"),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values("Weight (%)", ascending=False).reset_index(drop=True)


def reconciliation(rates_tidy: pd.DataFrame, table: pd.DataFrame, ref_area: str = "U2") -> dict:
    """Compare the summed contributions with the published headline rate.

    For an exhaustive decomposition (the 12 COICOP divisions) the sum should
    closely match the headline annual rate; the gap is rounding/chaining.
    """
    if table.empty:
        return {}
    sub = rates_tidy[(rates_tidy["ref_area"] == ref_area)
                     & (rates_tidy["item"] == cfg.HEADLINE_ITEM)].sort_values("date")
    headline = float(sub["value"].iloc[-1]) if not sub.empty else float("nan")
    total = float(table["Contribution (pp)"].sum())
    total_weight = float(table["Weight (%)"].sum())
    return {
        "sum_contributions": round(total, 2),
        "headline": round(headline, 2),
        "gap": round(total - headline, 2) if headline == headline else None,
        "total_weight": round(total_weight, 1),
    }
