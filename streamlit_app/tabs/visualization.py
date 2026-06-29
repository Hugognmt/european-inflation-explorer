"""Visualization tab — annual rate of change vs index level (two sub-tabs)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import _shared as sh
import charts
from inflation import service as svc


def render() -> None:
    sh.help_box("visualization")
    st.caption("Official HICP inflation is monthly — views work at monthly granularity.")
    rate_tab, index_tab = st.tabs(["📈 Annual rate of change", "💹 Index level"])
    with rate_tab:
        _render_measure(svc.RATE, key="rate")
    with index_tab:
        _render_measure(svc.INDEX, key="index")


def _render_measure(suffix: str, key: str) -> None:
    is_rate = suffix == svc.RATE
    unit = "Annual rate (%)" if is_rate else "Index level (2015 = 100)"
    data = sh.require_measure(suffix)

    chosen = st.multiselect("Series", options=sorted(data["label"].unique()),
                           default=sorted(data["label"].unique()), key=f"sel_{key}")
    view = data[data["label"].isin(chosen)].copy()
    if view.empty:
        st.warning("Pick at least one series.")
        return

    min_d, max_d = view["date"].min().date(), view["date"].max().date()
    default_start = max(min_d, (view["date"].max() - pd.DateOffset(years=3)).date())
    lo, hi = st.slider("Date range", min_value=min_d, max_value=max_d,
                       value=(default_start, max_d), key=f"slider_{key}")
    view = view[(view["date"].dt.date >= lo) & (view["date"].dt.date <= hi)]

    # KPI cards.
    latest = view.sort_values("date").groupby("label").tail(1).set_index("label")
    prev = view.sort_values("date").groupby("label").nth(-2)
    prev_idx = getattr(prev, "index", pd.Index([]))
    cards = st.columns(min(4, max(1, len(latest))))
    for i, (lab, row) in enumerate(latest.iterrows()):
        delta = None
        if lab in prev_idx and pd.notna(prev.loc[lab, "value"]):
            unit_d = "pp" if is_rate else "pts"
            delta = f"{row['value'] - prev.loc[lab, 'value']:+.2f} {unit_d}"
        value_str = f"{row['value']:.2f}%" if is_rate else f"{row['value']:.1f}"
        with cards[i % len(cards)]:
            st.metric(f"{lab} ({row['date']:%b %Y})", value_str, delta)

    target = svc.target() if is_rate else None
    st.plotly_chart(charts.series_line(view, unit, target), use_container_width=True, key=f"ts_{key}")

    # Momentum.
    view = view.sort_values(["label", "date"])
    if is_rate:
        view["mom"] = view.groupby("label")["value"].diff()
        y_label, title = "Δ vs previous month (pp)", "Month-over-month change (last 12m)"
    else:
        view["mom"] = view.groupby("label")["value"].pct_change() * 100
        y_label, title = "MoM change (%)", "Month-over-month % change (last 12m)"
    st.markdown(f"**{title}**")
    recent = view.groupby("label").tail(12)
    st.plotly_chart(charts.momentum_bar(recent, y_label), use_container_width=True, key=f"mom_{key}")

    with st.expander("Show underlying data"):
        st.dataframe(view[["date", "label", "value", "mom"]], use_container_width=True, hide_index=True)
