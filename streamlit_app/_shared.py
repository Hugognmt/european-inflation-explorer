"""Shared Streamlit helpers: caching and common selectors.

The UI talks to the core through ``inflation.service`` only.
"""

from __future__ import annotations

import _bootstrap  # noqa: F401  (ensures project root on sys.path)
import guide
import maths
import pandas as pd
import streamlit as st

from inflation import service as svc


def help_box(key: str) -> None:
    """Aide contextuelle dépliable en haut d'un onglet."""
    h = guide.tab_help(key)
    if h:
        with st.expander(f"ℹ️ {h['title']}"):
            st.markdown(h["body"])


def maths_box(key: str, expanded: bool = False) -> None:
    """Encart dépliable « Les maths derrière » pour une méthode."""
    m = maths.method(key)
    if not m:
        return
    with st.expander(f"📐 Les maths derrière — {m['title']}", expanded=expanded):
        st.markdown(m["intuition"])
        for formula in m.get("formulas", []):
            st.latex(formula)
        if m.get("params"):
            st.markdown("**Notations**")
            st.markdown(m["params"])
        if m.get("read"):
            st.markdown("**Comment lire**")
            st.markdown(m["read"])
        if m.get("refs"):
            st.caption(f"Réf. : {m['refs']}")


@st.cache_data(show_spinner=False)
def load_measure_cached(suffix: str) -> pd.DataFrame:
    return svc.load_measure(suffix)


def clear_data_cache() -> None:
    load_measure_cached.clear()


def require_measure(suffix: str) -> pd.DataFrame:
    data = load_measure_cached(suffix)
    if data.empty:
        st.info(
            f"No **{svc.suffix_name(suffix)}** series available yet. Go to "
            f"**Data Loader** and download some components with that measure selected."
        )
        st.stop()
    return data


def require_rates() -> pd.DataFrame:
    return require_measure(svc.RATE)


def area_selector(data: pd.DataFrame, key: str) -> str:
    areas = sorted(data["ref_area"].unique(), key=svc.area_name)
    default = areas.index("U2") if "U2" in areas else 0
    return st.selectbox("Reference area", options=areas, index=default,
                        format_func=svc.area_name, key=key)


def section(title: str, subtitle: str | None = None) -> None:
    st.markdown(f"### {title}")
    if subtitle:
        st.caption(subtitle)
