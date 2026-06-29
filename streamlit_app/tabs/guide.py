"""Onglet Guide — présentation, glossaire et méthodologie."""

from __future__ import annotations

import guide as content
import maths
import streamlit as st


def render() -> None:
    st.markdown(content.OVERVIEW)

    st.divider()
    st.subheader("📖 Glossaire")
    st.caption("Cliquez sur un terme pour le déplier.")
    for term, definition in content.GLOSSARY:
        with st.expander(term):
            st.markdown(definition)

    st.divider()
    st.subheader("🧭 Aide par onglet")
    for key in ["loader", "visualization", "decomposition", "seasonality", "forecasting"]:
        h = content.tab_help(key)
        with st.expander(h["title"]):
            st.markdown(h["body"])

    st.divider()
    st.subheader("🧮 Les formules")
    st.caption("Toutes les méthodes statistiques de l'appli, avec leurs équations.")
    for key in maths.ALL_KEYS:
        m = maths.method(key)
        with st.expander(m["title"]):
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
