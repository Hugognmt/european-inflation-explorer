"""Seasonality tab — understand the seasonal dynamic of inflation.

STL decomposition, the average seasonal pattern by calendar month, ACF/PACF
(seasonal lags), X-13ARIMA-SEATS seasonal adjustment, and a SARIMA model.
"""

from __future__ import annotations

import _shared as sh
import charts
import streamlit as st

from inflation import service as svc


def render() -> None:
    sh.help_box("seasonality")
    st.subheader("Inflation seasonality")
    st.caption("How the calendar drives the print — and how to model it out.")

    st.info(
        "📎 Seasonality lives in the **index level**: the year-over-year *annual rate* "
        "already nets out seasonality by construction, so it shows little. Use **Index "
        "level** here to study the seasonal dynamic; switch to the rate to model it directly."
    )
    measure = st.radio("Measure", options=[svc.INDEX, svc.RATE],
                       format_func=svc.suffix_name, horizontal=True, key="seas_measure")
    is_rate = measure == svc.RATE
    unit = "Annual rate (%)" if is_rate else "Index level (2015 = 100)"

    data = sh.require_measure(measure)
    labels = sorted(data["label"].unique())
    label = st.selectbox("Series", options=labels, key="seas_series")
    series = data[data["label"] == label].set_index("date")["value"]

    # Headline seasonality + stationarity metrics.
    strength = svc.seasonal_strength(series)
    rep = svc.stationarity_report(series)
    c1, c2, c3 = st.columns(3)
    c1.metric("Seasonal strength", f"{strength:.2f}" if strength is not None else "—",
              help="Hyndman's measure: 0 = none, →1 = strongly seasonal.")
    if "error" in rep:
        c2.metric("Stationarity", "—", rep["error"])
    else:
        c2.metric("Stationarity (ADF+KPSS)", rep["verdict"], f"recommended d = {rep['recommended_d']}")
    c3.metric("X-13 binary", "available" if svc.x13_available() else "not installed")

    if "error" not in rep:
        with st.expander("Détails des tests de stationnarité (ADF & KPSS)"):
            cc1, cc2 = st.columns(2)
            cc1.markdown("**ADF** (H₀ : racine unitaire)")
            cc1.json(rep["adf"])
            cc2.markdown("**KPSS** (H₀ : stationnaire)")
            cc2.json(rep["kpss"])
    sh.maths_box("adf")
    sh.maths_box("kpss")

    st.markdown("#### STL decomposition (trend / seasonal / residual)")
    st.plotly_chart(charts.stl(svc.stl_decomposition(series)), use_container_width=True)
    sh.maths_box("stl")

    st.markdown("#### Average seasonal pattern by calendar month")
    st.caption("Positive bars = months that typically push the series up; negative = down.")
    st.plotly_chart(charts.seasonal_pattern(svc.seasonal_pattern(series)), use_container_width=True)
    sh.maths_box("seasonal_strength")

    st.markdown("#### Autocorrelation (ACF / PACF)")
    st.caption("Spikes near lag 12 / 24 signal a yearly seasonal cycle.")
    st.plotly_chart(charts.acf_pacf(svc.autocorrelation(series)), use_container_width=True)
    sh.maths_box("acf_pacf")

    # --- X-13ARIMA-SEATS ---------------------------------------------------- #
    st.markdown("#### X-13ARIMA-SEATS seasonal adjustment")
    adj = svc.x13_adjustment(series)
    (st.success if adj.method.startswith("X-13") else st.info)(f"Method: **{adj.method}** — {adj.note}")
    st.plotly_chart(charts.seasonal_adjustment(adj), use_container_width=True)
    sh.maths_box("x13")

    # --- SARIMA ------------------------------------------------------------- #
    st.markdown("#### SARIMA model")
    st.caption("Seasonal ARIMA — SARIMA(p,d,q)(P,D,Q,s) with s = 12 (monthly).")
    auto = st.checkbox("Sélection automatique des ordres (AIC)", value=True, key="sar_auto")
    cols = st.columns(7)
    p = cols[0].number_input("p", 0, 5, 1, key="sar_p", disabled=auto)
    d = cols[1].number_input("d", 0, 2, 1, key="sar_d", disabled=auto)
    q = cols[2].number_input("q", 0, 5, 1, key="sar_q", disabled=auto)
    P = cols[3].number_input("P", 0, 3, 1, key="sar_P", disabled=auto)
    D = cols[4].number_input("D", 0, 2, 1, key="sar_D", disabled=auto)
    Q = cols[5].number_input("Q", 0, 3, 1, key="sar_Q", disabled=auto)
    horizon = cols[6].number_input("Horizon", 1, 24, 12, key="sar_h")

    if st.button("📐 Fit SARIMA & forecast", type="primary", key="sar_run"):
        with st.spinner("Fitting SARIMA… (la sélection AIC teste plusieurs modèles)"):
            result = svc.sarima_forecast(series, order=(p, d, q),
                                         seasonal_order=(P, D, Q, 12), horizon=int(horizon),
                                         auto=auto)
        if "error" in result.metrics:
            st.warning(result.metrics["error"])
        else:
            ud = "pp" if is_rate else "pts"
            nxt, prev = result.forecast.iloc[0], result.history.iloc[-1]
            if "selected_order" in result.metrics:
                st.caption(f"Ordres retenus par AIC : **{result.metrics['selected_order']}**")
            m1, m2, m3 = st.columns(3)
            m1.metric("AIC", f"{result.aic:.1f}")
            m2.metric("Holdout MAE", f"{result.holdout_mae:.2f} {ud}" if result.holdout_mae is not None else "—")
            m3.metric("Next value", f"{nxt:.2f}%" if is_rate else f"{nxt:.1f}", f"{nxt - prev:+.2f} {ud}")
            st.plotly_chart(charts.sarima_forecast(result, unit=unit), use_container_width=True)
            fc_df = result.forecast.rename("forecast").round(2).to_frame()
            fc_df.index = fc_df.index.strftime("%Y-%m")
            st.dataframe(fc_df, use_container_width=True)

            # Residual diagnostics — is the model adequate?
            st.markdown("##### Diagnostic des résidus (le modèle est-il adéquat ?)")
            lb = result.ljung_box
            if not lb.empty:
                ok = bool(lb["white_noise"].all())
                (st.success if ok else st.warning)(
                    "Résidus ≈ bruit blanc ✅ (modèle adéquat)" if ok else
                    "Autocorrélation résiduelle détectée ⚠️ — essayez d'autres ordres."
                )
                st.dataframe(lb, use_container_width=True, hide_index=True)
            d1, d2 = st.columns(2)
            with d1:
                st.plotly_chart(charts.residual_acf(result.resid), use_container_width=True)
            with d2:
                st.plotly_chart(charts.residual_plot(result.resid), use_container_width=True)
            sh.maths_box("ljung_box")
    sh.maths_box("sarima")
