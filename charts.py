"""Plotly figure builders for the Dash front-end.

Framework-agnostic by design: depends only on plotly + pandas and the
``inflation.service`` data contract. A Plotly ``Figure`` is a pure data object,
so the Dash app renders these via ``dcc.Graph`` (the retired Streamlit app used
the same builders via ``st.plotly_chart``).
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# --------------------------------------------------------------------------- #
# House style
# --------------------------------------------------------------------------- #
TEMPLATE = "plotly_white"
PALETTE = ["#2563eb", "#dc2626", "#059669", "#d97706", "#7c3aed", "#0891b2", "#db2777", "#475569"]
FONT = dict(family="Inter, Segoe UI, Helvetica, Arial, sans-serif", size=13, color="#0f172a")
GRID = "#e2e8f0"


def _style(fig: go.Figure, height: int = 460, legend: bool = True) -> go.Figure:
    fig.update_layout(
        template=TEMPLATE,
        font=FONT,
        height=height,
        margin=dict(t=40, r=20, b=10, l=10),
        hovermode="x unified",
        plot_bgcolor="white",
        paper_bgcolor="white",
        colorway=PALETTE,
        legend=(
            dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None)
            if legend
            else dict()
        ),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def empty(message: str = "No data") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=15, color="#64748b"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _style(fig, height=300, legend=False)


# --------------------------------------------------------------------------- #
# Visualization tab
# --------------------------------------------------------------------------- #
def series_line(view: pd.DataFrame, unit: str, target: float | None = None) -> go.Figure:
    if view.empty:
        return empty()
    fig = px.line(
        view, x="date", y="value", color="label", markers=True,
        color_discrete_sequence=PALETTE,
        labels={"date": "Date", "value": unit, "label": "Series"},
    )
    if target is not None:
        fig.add_hline(y=target, line_dash="dash", line_color="#94a3b8",
                      annotation_text=f"ECB target {target:.0f}%", annotation_position="bottom right")
    fig.update_yaxes(title=unit)
    return _style(fig, height=520)


def momentum_bar(recent: pd.DataFrame, y_label: str) -> go.Figure:
    if recent.empty:
        return empty()
    fig = px.bar(recent, x="date", y="mom", color="label", barmode="group",
                 color_discrete_sequence=PALETTE,
                 labels={"date": "Date", "mom": y_label, "label": "Series"})
    return _style(fig, height=380)


# --------------------------------------------------------------------------- #
# Decomposition tab
# --------------------------------------------------------------------------- #
def core_vs_headline(cvh: pd.DataFrame, target: float) -> go.Figure:
    if cvh.empty:
        return empty("Download Headline + Core annual rates for this area.")
    fig = go.Figure()
    fig.add_bar(x=cvh.index, y=cvh["gap_headline_minus_core"], name="Gap (headline − core)",
                marker_color="rgba(148,163,184,0.45)")
    fig.add_scatter(x=cvh.index, y=cvh["headline"], name="Headline", mode="lines",
                    line=dict(color=PALETTE[0], width=2.5))
    fig.add_scatter(x=cvh.index, y=cvh["core"], name="Core (ex energy & food)", mode="lines",
                    line=dict(color=PALETTE[1], width=2.5))
    fig.add_hline(y=target, line_dash="dash", line_color="#94a3b8")
    fig.update_layout(barmode="overlay", yaxis_title="Annual rate / gap (pp)")
    return _style(fig, height=460)


def contributions(contrib: pd.DataFrame, tail: int = 24) -> go.Figure:
    if contrib.empty:
        return empty("Need component annual rates to compute contributions.")
    parts = contrib.drop(columns=["Total (sum of parts)"], errors="ignore").tail(tail)
    fig = px.bar(parts, x=parts.index, y=parts.columns, color_discrete_sequence=PALETTE,
                 labels={"value": "Contribution (pp)", "x": "Date", "variable": "Component"})
    fig.update_layout(barmode="relative", yaxis_title="Contribution to headline (pp)")
    return _style(fig, height=460)


# --------------------------------------------------------------------------- #
# Diagnostics tab
# --------------------------------------------------------------------------- #
def stl(decomp: pd.DataFrame) -> go.Figure:
    if decomp.empty:
        return empty("Need ≥ 24 monthly observations for STL.")
    fig = make_subplots(rows=4, cols=1, shared_xaxes=True,
                        subplot_titles=["Observed", "Trend", "Seasonal", "Residual"])
    for i, (col, color) in enumerate(
        zip(["observed", "trend", "seasonal", "resid"], PALETTE), start=1
    ):
        fig.add_scatter(x=decomp.index, y=decomp[col], mode="lines", name=col,
                        line=dict(color=color), row=i, col=1)
    fig.update_layout(showlegend=False)
    return _style(fig, height=640, legend=False)


def acf_pacf(ac: pd.DataFrame) -> go.Figure:
    if ac.empty:
        return empty("Not enough data for ACF/PACF.")
    fig = make_subplots(rows=1, cols=2, subplot_titles=["ACF", "PACF"])
    fig.add_bar(x=ac["lag"], y=ac["acf"], marker_color=PALETTE[0], row=1, col=1)
    fig.add_bar(x=ac["lag"], y=ac["pacf"], marker_color=PALETTE[4], row=1, col=2)
    conf = float(ac["conf"].iloc[0])
    for c in (1, 2):
        fig.add_hline(y=conf, line_dash="dot", line_color="#dc2626", row=1, col=c)
        fig.add_hline(y=-conf, line_dash="dot", line_color="#dc2626", row=1, col=c)
    fig.update_layout(showlegend=False)
    return _style(fig, height=360, legend=False)


def volatility(vol: pd.Series) -> go.Figure:
    vol = vol.dropna()
    if vol.empty:
        return empty()
    fig = px.area(x=vol.index, y=vol.values, color_discrete_sequence=[PALETTE[5]],
                  labels={"x": "Date", "y": "Std of Δ (pp)"})
    return _style(fig, height=320, legend=False)


def correlation(corr: pd.DataFrame) -> go.Figure:
    if corr.empty:
        return empty("Load at least two series to see a correlation matrix.")
    fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu",
                    zmin=-1, zmax=1, aspect="auto")
    return _style(fig, height=460, legend=False)


# --------------------------------------------------------------------------- #
# Seasonality tab
# --------------------------------------------------------------------------- #
def seasonal_pattern(pattern: pd.DataFrame) -> go.Figure:
    """Average seasonal effect by calendar month (bar)."""
    if pattern.empty:
        return empty("Need ≥ 24 monthly observations to estimate seasonality.")
    colors = ["#dc2626" if v >= 0 else "#2563eb" for v in pattern["seasonal"]]
    fig = go.Figure(go.Bar(x=pattern["month"], y=pattern["seasonal"], marker_color=colors))
    fig.add_hline(y=0, line_color="#94a3b8")
    fig.update_layout(yaxis_title="Avg seasonal effect", xaxis_title="Month")
    return _style(fig, height=360, legend=False)


def seasonal_adjustment(adj) -> go.Figure:
    """``adj`` is an inflation.service.SeasonalAdjustment.

    Top: observed vs seasonally-adjusted. Bottom: estimated seasonal factor.
    """
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.62, 0.38],
                        subplot_titles=[f"Observed vs seasonally adjusted ({adj.method})",
                                        "Seasonal factor"])
    fig.add_scatter(x=adj.observed.index, y=adj.observed.values, name="Observed",
                    mode="lines", line=dict(color="#94a3b8"), row=1, col=1)
    fig.add_scatter(x=adj.seasonally_adjusted.index, y=adj.seasonally_adjusted.values,
                    name="Seasonally adjusted", mode="lines",
                    line=dict(color="#2563eb", width=2.5), row=1, col=1)
    fig.add_bar(x=adj.seasonal.index, y=adj.seasonal.values, name="Seasonal",
                marker_color="rgba(220,38,38,0.55)", row=2, col=1)
    return _style(fig, height=520)


def sarima_forecast(result, unit: str = "Value") -> go.Figure:
    """``result`` is an inflation.service.SarimaResult."""
    if result.forecast.empty:
        return empty(result.metrics.get("error", "SARIMA could not be estimated."))
    fig = go.Figure()
    hist = result.history.tail(60)
    fig.add_scatter(x=hist.index, y=hist.values, name="History", mode="lines",
                    line=dict(color="#475569", width=2))
    fit = result.fitted.reindex(hist.index)
    fig.add_scatter(x=fit.index, y=fit.values, name="In-sample fit", mode="lines",
                    line=dict(color="#059669", dash="dot"))
    # Confidence band.
    fig.add_scatter(x=list(result.ci_upper.index) + list(result.ci_lower.index[::-1]),
                    y=list(result.ci_upper.values) + list(result.ci_lower.values[::-1]),
                    fill="toself", fillcolor="rgba(220,38,38,0.12)", line=dict(width=0),
                    name="95% CI", hoverinfo="skip")
    fc_x = [result.history.index[-1], *result.forecast.index]
    fc_y = [result.history.iloc[-1], *result.forecast.values]
    fig.add_scatter(x=fc_x, y=fc_y, name="SARIMA forecast", mode="lines+markers",
                    line=dict(color="#dc2626", width=2.5))
    fig.update_layout(yaxis_title=unit)
    return _style(fig, height=480)


# --------------------------------------------------------------------------- #
# Forecasting tab
# --------------------------------------------------------------------------- #
def forecast(result, unit: str = "Annual rate (%)") -> go.Figure:
    """``result`` is an inflation.models.forecasting.ForecastResult."""
    fig = go.Figure()
    hist = result.history.tail(60)
    fig.add_scatter(x=hist.index, y=hist.values, name="History", mode="lines",
                    line=dict(color="#475569", width=2))
    if not result.backtest_pred.empty:
        fig.add_scatter(x=result.backtest_pred.index, y=result.backtest_pred.values,
                        name="Backtest prediction", mode="lines+markers",
                        line=dict(color=PALETTE[0], dash="dot"))
    # 95% prediction-interval band (from walk-forward residuals), if present.
    lo = getattr(result, "ci_lower", None)
    hi = getattr(result, "ci_upper", None)
    if lo is not None and hi is not None and not lo.empty and not hi.empty:
        fig.add_scatter(x=list(hi.index) + list(lo.index[::-1]),
                        y=list(hi.values) + list(lo.values[::-1]),
                        fill="toself", fillcolor="rgba(220,38,38,0.12)", line=dict(width=0),
                        name="95% PI", hoverinfo="skip")
    fc_x = [result.history.index[-1], *result.forecast.index]
    fc_y = [result.history.iloc[-1], *result.forecast.values]
    fig.add_scatter(x=fc_x, y=fc_y, name="Forecast", mode="lines+markers",
                    line=dict(color=PALETTE[1], width=2.5))
    fig.update_layout(yaxis_title=unit)
    return _style(fig, height=480)


def residual_acf(resid: pd.Series, nlags: int = 24) -> go.Figure:
    """ACF of model residuals — flat bars within the bands ⇒ white noise."""
    r = pd.Series(resid).dropna().astype(float)
    if len(r) < 8:
        return empty("Not enough residuals for an ACF.")
    from statsmodels.tsa.stattools import acf as _acf
    nlags = int(min(nlags, max(1, len(r) // 2 - 1)))
    vals = _acf(r, nlags=nlags, fft=True)
    conf = 1.96 / (len(r) ** 0.5)
    fig = go.Figure(go.Bar(x=list(range(len(vals))), y=vals, marker_color=PALETTE[0]))
    fig.add_hline(y=conf, line_dash="dot", line_color="#dc2626")
    fig.add_hline(y=-conf, line_dash="dot", line_color="#dc2626")
    fig.update_layout(xaxis_title="Lag", yaxis_title="Residual ACF")
    return _style(fig, height=320, legend=False)


def residual_plot(resid: pd.Series) -> go.Figure:
    """Standardised-looking residual line around zero."""
    r = pd.Series(resid).dropna().astype(float)
    if r.empty:
        return empty("No residuals.")
    fig = go.Figure(go.Scatter(x=r.index, y=r.values, mode="lines", line=dict(color=PALETTE[5])))
    fig.add_hline(y=0, line_color="#94a3b8")
    fig.update_layout(yaxis_title="Residual")
    return _style(fig, height=300, legend=False)


def backtest_scores(board: pd.DataFrame) -> go.Figure:
    """Grouped bar of MASE per model from the bake-off table."""
    if board is None or board.empty or "MASE" not in board.columns:
        return empty("Run the model bake-off to compare scores.")
    colors = ["#059669" if v < 1 else "#dc2626" for v in board["MASE"]]
    fig = go.Figure(go.Bar(x=board["Model"], y=board["MASE"], marker_color=colors))
    fig.add_hline(y=1.0, line_dash="dash", line_color="#94a3b8",
                  annotation_text="seasonal naive (MASE = 1)", annotation_position="top left")
    fig.update_layout(yaxis_title="MASE (lower is better)")
    return _style(fig, height=340, legend=False)


def feature_importance(importance: pd.Series, top: int = 12) -> go.Figure:
    if importance is None or importance.empty:
        return empty("No feature importance for this model.")
    imp = importance.head(top)
    fig = go.Figure(go.Bar(x=imp.values, y=imp.index, orientation="h", marker_color=PALETTE[0]))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    return _style(fig, height=360, legend=False)


# --------------------------------------------------------------------------- #
# Inflation-swaps (quant) tab
# --------------------------------------------------------------------------- #
def zc_swap_curve(curve: pd.Series, forward_df: pd.DataFrame | None = None) -> go.Figure:
    """ZC inflation swap rate (breakeven) vs tenor, plus the 1y forward curve.

    ``curve`` is a Series indexed by tenor (years) with rate fractions.
    """
    if curve is None or curve.empty:
        return empty("Enter a swap curve to price.")
    fig = go.Figure()
    fig.add_scatter(x=list(curve.index), y=(curve * 100).tolist(), name="ZC swap rate",
                    mode="lines+markers", line=dict(color=PALETTE[0], width=2.5))
    if forward_df is not None and not forward_df.empty:
        fig.add_scatter(x=forward_df["t"], y=(forward_df["forward"] * 100), name="1y forward",
                        mode="lines+markers", line=dict(color=PALETTE[1], dash="dot"))
    fig.update_layout(xaxis_title="Tenor (years)", yaxis_title="Rate (%)")
    return _style(fig, height=420)


def projected_index(path_df: pd.DataFrame, base_index: float | None = None) -> go.Figure:
    """Projected HICP index level path implied by the swap curve."""
    if path_df is None or path_df.empty:
        return empty("Price a swap to see the projected index path.")
    fig = go.Figure()
    fig.add_scatter(x=path_df["t"], y=path_df["projected_index"], name="Projected index",
                    mode="lines+markers", line=dict(color=PALETTE[4], width=2.5))
    if base_index is not None:
        fig.add_hline(y=base_index, line_dash="dash", line_color="#94a3b8",
                      annotation_text=f"base = {base_index:.1f}", annotation_position="bottom right")
    fig.update_layout(xaxis_title="Years ahead", yaxis_title="Index level (2015 = 100)")
    return _style(fig, height=380, legend=False)


# --------------------------------------------------------------------------- #
# ECAN — HICP component breakdown tab
# --------------------------------------------------------------------------- #
def weight_treemap(table: pd.DataFrame) -> go.Figure:
    """Treemap: box size = basket weight, colour = annual rate (diverging)."""
    if table is None or table.empty:
        return empty("Retrieve components + weights to see the breakdown.")
    fig = px.treemap(
        table, path=[px.Constant("HICP"), "Component"], values="Weight (%)",
        color="Annual rate (%)", color_continuous_scale="RdBu_r", color_continuous_midpoint=0,
        custom_data=["Annual rate (%)", "Contribution (pp)"],
    )
    fig.update_traces(
        hovertemplate="<b>%{label}</b><br>Weight: %{value:.1f}%"
        "<br>Rate: %{customdata[0]:.2f}%<br>Contribution: %{customdata[1]:.2f} pp<extra></extra>")
    fig.update_layout(margin=dict(t=30, r=10, b=10, l=10), height=460,
                      coloraxis_colorbar=dict(title="Rate %"))
    return fig


def contribution_bar(table: pd.DataFrame) -> go.Figure:
    """Horizontal bar of each component's contribution to headline (pp)."""
    if table is None or table.empty:
        return empty("Retrieve components + weights to see contributions.")
    t = table.sort_values("Contribution (pp)")
    colors = ["#dc2626" if v >= 0 else "#2563eb" for v in t["Contribution (pp)"]]
    fig = go.Figure(go.Bar(x=t["Contribution (pp)"], y=t["Component"], orientation="h",
                           marker_color=colors))
    fig.add_vline(x=0, line_color="#94a3b8")
    fig.update_layout(xaxis_title="Contribution to headline (pp)", yaxis_title=None)
    return _style(fig, height=460, legend=False)
