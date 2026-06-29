"""Decomposition tab — core vs headline and component contributions."""

from __future__ import annotations

import streamlit as st

import _shared as sh
import charts
from inflation import service as svc


def render() -> None:
    sh.help_box("decomposition")
    st.subheader("Inflation decomposition")
    st.caption("Core vs headline, component contributions, and a data-driven read of the print.")

    rates = sh.require_rates()
    area = sh.area_selector(rates, key="decomp_area")

    st.markdown("#### Read of the print")
    for line in svc.narrative(rates, area=area):
        st.markdown(f"- {line}")

    snap = svc.latest_snapshot(rates, area=area)
    if not snap.empty:
        st.markdown("#### Component snapshot")
        st.dataframe(snap, use_container_width=True, hide_index=True)

    st.markdown("#### Core vs headline")
    st.plotly_chart(charts.core_vs_headline(svc.core_vs_headline(rates, area=area), svc.target()),
                    use_container_width=True)

    st.markdown("#### Contributions to headline (approx.)")
    st.caption("Contribution ≈ basket weight × component annual rate. Weights fetched live from the ECB.")
    if st.button("Compute contributions (fetch weights)", key="decomp_contrib"):
        with st.spinner("Fetching basket weights from the ECB…"):
            weights = svc.fetch_basket_weights(area, svc.DECOMPOSITION_ITEMS)
        if not weights:
            st.warning("Could not retrieve weights for this area.")
        else:
            st.write("Latest basket weights: "
                     + ", ".join(f"{svc.item_name(k)} {v*100:.1f}%" for k, v in weights.items()))
            contrib = svc.contributions(rates, weights, area=area)
            st.plotly_chart(charts.contributions(contrib), use_container_width=True)
            if not contrib.empty:
                st.dataframe(contrib.tail(12).round(2), use_container_width=True)
    sh.maths_box("contributions")
