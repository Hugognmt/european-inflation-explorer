"""European Inflation Explorer — Streamlit front-end.

A trader's workbench for euro-area / EU HICP inflation, served on the shared
``inflation`` core via the ``inflation.service`` facade. Run with:

    streamlit run streamlit_app/app.py
"""

from __future__ import annotations

import _bootstrap  # noqa: F401  (project root on sys.path)
import streamlit as st

from inflation import service as svc
from tabs import decomposition, forecasting, guide, loader, seasonality, visualization

st.set_page_config(page_title="European Inflation Explorer", page_icon="📈",
                   layout="wide", initial_sidebar_state="expanded")

# --- light professional styling ------------------------------------------- #
st.markdown(
    """
    <style>
      .block-container {padding-top: 2.2rem; max-width: 1400px;}
      [data-testid="stMetricValue"] {font-size: 1.6rem;}
      h1 {font-weight: 700; letter-spacing: -0.5px;}
      .stTabs [data-baseweb="tab-list"] {gap: 4px;}
      .stTabs [data-baseweb="tab"] {padding: 8px 16px; border-radius: 8px 8px 0 0;}
    </style>
    """,
    unsafe_allow_html=True,
)

svc.ensure_storage()

with st.sidebar:
    st.markdown("## 📈 Inflation Explorer")
    st.caption("Euro-area & EU HICP · live ECB data")
    st.divider()
    inv = svc.inventory()
    st.metric("Series on disk", len(inv))
    if not inv.empty:
        st.metric("Latest data point", inv["end"].max().strftime("%b %Y"))
    st.caption(f"Storage: `{svc.data_dir_name()}/`")
    st.divider()
    st.caption("Source: ECB Data Portal — ICP / HICP dataflow.")

st.title("European Inflation Explorer")
st.caption(
    "Load ECB HICP series · visualize as annual rate or index level · "
    "decompose core vs headline · run statistical diagnostics · forecast with ML."
)

t_load, t_viz, t_decomp, t_seas, t_fc, t_guide = st.tabs(
    ["📥 Data Loader", "📊 Visualization", "🧮 Decomposition", "🗓️ Seasonality",
     "🤖 Forecasting", "📚 Guide"]
)

with t_load:
    loader.render()
with t_viz:
    visualization.render()
with t_decomp:
    decomposition.render()
with t_seas:
    seasonality.render()
with t_fc:
    forecasting.render()
with t_guide:
    guide.render()
