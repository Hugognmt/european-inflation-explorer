"""Data Loader tab."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import _shared as sh
from inflation import service as svc


def render() -> None:
    sh.help_box("loader")
    st.subheader("Download ECB inflation series")
    st.write(
        "Pick reference areas and inflation components, then download them from the "
        f"ECB Data Portal. Files are saved as CSV into `{svc.data_dir_name()}/`."
    )

    areas_cat, items_cat, measures_cat = svc.reference_areas(), svc.components(), svc.measures()

    col1, col2 = st.columns(2)
    with col1:
        areas = st.multiselect("Reference area(s)", options=list(areas_cat), default=["U2"],
                               format_func=lambda a: f"{a} — {areas_cat[a]}")
        items = st.multiselect("Inflation component(s)", options=list(items_cat),
                              default=[svc.HEADLINE_ITEM, svc.CORE_ITEM, *svc.DECOMPOSITION_ITEMS],
                              format_func=svc.item_name)
    with col2:
        suffixes = st.multiselect("Measure(s)", options=list(measures_cat),
                                  default=[svc.RATE, svc.INDEX], format_func=svc.suffix_name)
        start = st.text_input("Start period (year or YYYY-MM)", value=svc.default_start())
        end = st.text_input("End period (optional)", value="")

    st.caption(
        "💡 Download both the **Annual rate of change** and the **Index level** measures "
        "to unlock both views in Visualization. Decomposition & Diagnostics use annual rates."
    )

    if st.button("⬇️ Fetch & save", type="primary"):
        if not areas or not items or not suffixes:
            st.warning("Select at least one area, component and measure.")
        else:
            combos = [(a, i, s) for a in areas for i in items for s in suffixes]
            progress = st.progress(0.0)
            results = []
            for n, (area, item, suf) in enumerate(combos, start=1):
                results.append(svc.download(area, item, suf, start=start.strip() or None,
                                            end=end.strip() or None))
                progress.progress(n / len(combos))
            sh.clear_data_cache()
            st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Saved series")
    inv = svc.inventory()
    if inv.empty:
        st.info("No data downloaded yet.")
        return

    show = inv.assign(
        area=inv["ref_area"].map(svc.area_name),
        component=inv["item"].map(svc.item_name),
        measure=inv["suffix"].map(svc.suffix_name),
        span=lambda d: d["start"].dt.strftime("%Y-%m") + " → " + d["end"].dt.strftime("%Y-%m"),
    )[["area", "component", "measure", "span", "n"]]
    st.dataframe(show, use_container_width=True, hide_index=True)

    with st.expander("Download CSV files"):
        for path in svc.saved_files():
            st.download_button(f"⬇️ {path.name}", data=path.read_bytes(), file_name=path.name,
                               mime="text/csv", key=f"dl_{path.name}")
