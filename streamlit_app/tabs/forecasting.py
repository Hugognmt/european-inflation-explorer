"""Forecasting tab — ML models with walk-forward backtest."""

from __future__ import annotations

import streamlit as st

import _shared as sh
import charts
from inflation import service as svc


def render() -> None:
    sh.help_box("forecasting")
    st.subheader("Machine-learning forecasting")
    rates = sh.require_rates()

    labels = sorted(rates["label"].unique())
    c1, c2, c3 = st.columns([3, 2, 2])
    label = c1.selectbox("Series to forecast", options=labels, key="ml_series")
    model_name = c2.selectbox("Model", options=svc.forecast_models(), key="ml_model")
    horizon = c3.slider("Horizon (months)", 1, 24, 12, key="ml_horizon")

    c4, c5 = st.columns(2)
    test_size = c4.slider("Backtest window (months)", 6, 36, 12, key="ml_test")
    lags = c5.multiselect("Lag features (months)", [1, 2, 3, 6, 9, 12, 18, 24],
                          default=[1, 2, 3, 6, 12], key="ml_lags")

    series = rates[rates["label"] == label].set_index("date")["value"]

    if st.button("🤖 Train & forecast", type="primary", key="ml_run"):
        with st.spinner("Training, backtesting and projecting…"):
            result = svc.run_forecast(series, model_name, horizon=horizon,
                                      lags=lags or None, test_size=test_size)
        if "error" in result.metrics:
            st.warning(result.metrics["error"])
            return

        m = result.metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Backtest MAE", f"{m['MAE']:.2f} pp")
        m2.metric("Backtest RMSE", f"{m['RMSE']:.2f} pp")
        m3.metric("MASE", f"{m['MASE']:.2f}",
                  "beats naïf" if m["MASE"] < 1 else "worse than naïf",
                  help="MASE < 1 ⇒ le modèle bat le naïf saisonnier.")
        m4.metric("Next print", f"{result.forecast.iloc[0]:.2f}%",
                  f"{result.forecast.iloc[0] - result.history.iloc[-1]:+.2f} pp")

        st.markdown(f"#### {model_name}: history, backtest & forecast (95% PI)")
        st.plotly_chart(charts.forecast(result), use_container_width=True)

        cc1, cc2 = st.columns(2)
        with cc1:
            st.markdown("#### Forecast path")
            fc_df = result.forecast.rename("forecast (%)").round(2).to_frame()
            if not result.ci_lower.empty:
                fc_df["low"] = result.ci_lower.round(2).values
                fc_df["high"] = result.ci_upper.round(2).values
            fc_df.index = fc_df.index.strftime("%Y-%m")
            st.dataframe(fc_df, use_container_width=True)
        with cc2:
            st.markdown("#### Feature importance")
            st.plotly_chart(charts.feature_importance(result.feature_importance),
                            use_container_width=True)
        sh.maths_box("ml_features")
        sh.maths_box("backtest")
        sh.maths_box("prediction_intervals")

    st.divider()
    st.markdown("#### Model bake-off")
    st.caption("Backtest every model — ML, naïve baselines **and SARIMA** — and rank by MASE "
               "(SARIMA auto-selects its orders, so this takes a few extra seconds).")
    if st.button("🏁 Compare all models", key="ml_compare"):
        with st.spinner("Backtesting all models…"):
            board = svc.compare_models(series, lags=lags or None, test_size=test_size)
        if board.empty:
            st.warning("Not enough history to backtest.")
        else:
            st.dataframe(board, use_container_width=True, hide_index=True)
            st.plotly_chart(charts.backtest_scores(board), use_container_width=True)
            st.success(f"Best by MASE: **{board.iloc[0]['Model']}** ({board.iloc[0]['MASE']:.2f})")
        sh.maths_box("metrics")
