"""Dash callbacks. All data access goes through ``inflation.service``; all
figures come from the shared ``charts`` module."""

from __future__ import annotations

import _bootstrap  # noqa: F401
import charts
import dash_bootstrap_components as dbc
import pandas as pd
from dash import Input, Output, State, callback, ctx, dcc, html, no_update

from inflation import service as svc


# --------------------------------------------------------------------------- #
# Small render helpers
# --------------------------------------------------------------------------- #
def _table(df: pd.DataFrame):
    if df is None or df.empty:
        return html.Em("No data.", className="text-muted")
    return dbc.Table.from_dataframe(df, striped=True, hover=True, size="sm", responsive=True)


def _kv_table(d: dict):
    rows = [html.Tr([html.Th(str(k)), html.Td(str(v))]) for k, v in d.items()]
    return dbc.Table(html.Tbody(rows), size="sm", borderless=True)


def _metric(title: str, value: str, sub: str = "") -> dbc.Col:
    return dbc.Col(dbc.Card(dbc.CardBody([
        html.Div(title, className="text-muted small"),
        html.Div(value, className="fs-4 fw-bold"),
        html.Div(sub, className="small text-secondary"),
    ]), className="shadow-sm border-0"))


def _opts(labels):
    return [{"label": l, "value": l} for l in labels]


def _keep(current, labels):
    if current in labels:
        return current
    return labels[0] if labels else None


# In-memory cache mirroring Streamlit's @st.cache_data. Keyed by the data
# signature (file names + mtimes via the service), so it invalidates itself
# automatically after a download. Avoids re-reading every CSV on each callback.
_MEASURE_CACHE: dict = {}


def _load_measure(measure: str) -> pd.DataFrame:
    key = (measure, svc.data_signature())
    if key not in _MEASURE_CACHE:
        _MEASURE_CACHE.clear()  # only ever hold the current data version
        _MEASURE_CACHE[key] = svc.load_measure(measure)
    return _MEASURE_CACHE[key]


def _rate_series(label: str) -> pd.Series:
    return _measure_series(label, svc.RATE)


def _measure_series(label: str, measure: str) -> pd.Series:
    data = _load_measure(measure)
    return data[data["label"] == label].set_index("date")["value"]


# --------------------------------------------------------------------------- #
# Populate data-dependent dropdowns when tabs switch
# --------------------------------------------------------------------------- #
@callback(
    Output("dec-area", "options"), Output("dec-area", "value"),
    Output("fc-series", "options"), Output("fc-series", "value"),
    Output("ecan-area", "options"), Output("ecan-area", "value"),
    Input("tabs", "active_tab"),
    State("dec-area", "value"), State("fc-series", "value"), State("ecan-area", "value"),
)
def populate_dropdowns(_active, dec_area, fc_series, ecan_area):
    rates = _load_measure(svc.RATE)
    if rates.empty:
        return [], None, [], None, [], None
    areas = sorted(rates["ref_area"].unique(), key=svc.area_name)
    area_opts = [{"label": svc.area_name(a), "value": a} for a in areas]
    labels = sorted(rates["label"].unique())
    dec_val = dec_area if dec_area in areas else ("U2" if "U2" in areas else areas[0])
    ecan_val = ecan_area if ecan_area in areas else dec_val
    return area_opts, dec_val, _opts(labels), _keep(fc_series, labels), area_opts, ecan_val


@callback(
    Output("seas-series", "options"), Output("seas-series", "value"),
    Input("seas-measure", "value"), Input("tabs", "active_tab"),
    State("seas-series", "value"),
)
def seas_series_options(measure, _active, current):
    data = _load_measure(measure)
    if data.empty:
        return [], None
    labels = sorted(data["label"].unique())
    return _opts(labels), _keep(current, labels)


# --------------------------------------------------------------------------- #
# Data Loader
# --------------------------------------------------------------------------- #
@callback(
    Output("load-status", "children"), Output("load-inventory", "children"),
    Input("load-btn", "n_clicks"), Input("tabs", "active_tab"),
    State("load-areas", "value"), State("load-items", "value"),
    State("load-measures", "value"), State("load-start", "value"),
)
def do_load(_n, active, areas, items, measures, start):
    status = no_update
    if ctx.triggered_id == "load-btn":
        if not (areas and items and measures):
            status = dbc.Alert("Select at least one area, component and measure.", color="warning")
        else:
            recs = [svc.download(a, i, s, start=(start or None))
                    for a in areas for i in items for s in measures]
            status = _table(pd.DataFrame(recs))
    elif active != "loader":
        return no_update, no_update

    inv = svc.inventory()
    if inv.empty:
        return status, html.Em("No data downloaded yet.", className="text-muted")
    show = inv.assign(
        area=inv["ref_area"].map(svc.area_name),
        component=inv["item"].map(svc.item_name),
        measure=inv["suffix"].map(svc.suffix_name),
        span=lambda d: d["start"].dt.strftime("%Y-%m") + " → " + d["end"].dt.strftime("%Y-%m"),
    )[["area", "component", "measure", "span", "n"]]
    return status, _table(show)


# --------------------------------------------------------------------------- #
# Visualization
# --------------------------------------------------------------------------- #
@callback(
    Output("viz-series", "options"), Output("viz-series", "value"),
    Input("viz-measure", "value"), Input("tabs", "active_tab"),
    State("viz-series", "value"),
)
def viz_series_options(measure, _active, current):
    data = _load_measure(measure)
    if data.empty:
        return [], []
    labels = sorted(data["label"].unique())
    keep = [c for c in (current or []) if c in labels] or labels
    return _opts(labels), keep


@callback(
    Output("viz-line", "figure"), Output("viz-mom", "figure"),
    Input("viz-measure", "value"), Input("viz-series", "value"), Input("viz-lookback", "value"),
)
def viz_graphs(measure, series, lookback):
    data = _load_measure(measure)
    if data.empty or not series:
        msg = charts.empty("Download series with this measure in the Data Loader.")
        return msg, msg
    is_rate = measure == svc.RATE
    unit = "Annual rate (%)" if is_rate else "Index level (2015 = 100)"
    view = data[data["label"].isin(series)].copy()
    if lookback:
        cutoff = view["date"].max() - pd.DateOffset(years=lookback)
        view = view[view["date"] >= cutoff]
    line = charts.series_line(view, unit, svc.target() if is_rate else None)

    view = view.sort_values(["label", "date"])
    if is_rate:
        view["mom"] = view.groupby("label")["value"].diff()
        y_label = "Δ vs previous month (pp)"
    else:
        view["mom"] = view.groupby("label")["value"].pct_change() * 100
        y_label = "MoM change (%)"
    mom = charts.momentum_bar(view.groupby("label").tail(12), y_label)
    return line, mom


# --------------------------------------------------------------------------- #
# Decomposition
# --------------------------------------------------------------------------- #
@callback(
    Output("dec-narrative", "children"), Output("dec-snapshot", "children"),
    Output("dec-cvh", "figure"),
    Input("dec-area", "value"),
)
def decomposition(area):
    if not area:
        return "", "", charts.empty("Download annual-rate components first.")
    rates = _load_measure(svc.RATE)
    narrative = html.Ul([html.Li(_md(n)) for n in svc.narrative(rates, area=area)])
    snap = svc.latest_snapshot(rates, area=area)
    cvh = charts.core_vs_headline(svc.core_vs_headline(rates, area=area), svc.target())
    return narrative, _table(snap), cvh


@callback(
    Output("dec-weights", "children"), Output("dec-contrib", "figure"),
    Input("dec-contrib-btn", "n_clicks"), State("dec-area", "value"),
    prevent_initial_call=True,
)
def decomposition_contrib(_n, area):
    if not area:
        return "", charts.empty()
    weights = svc.fetch_basket_weights(area, svc.DECOMPOSITION_ITEMS)
    if not weights:
        return "Could not retrieve weights for this area.", charts.empty()
    rates = _load_measure(svc.RATE)
    text = "Latest basket weights: " + ", ".join(
        f"{svc.item_name(k)} {v*100:.1f}%" for k, v in weights.items())
    return text, charts.contributions(svc.contributions(rates, weights, area=area))


# --------------------------------------------------------------------------- #
# Seasonality
# --------------------------------------------------------------------------- #
@callback(
    Output("seas-summary", "children"), Output("seas-stl", "figure"),
    Output("seas-pattern", "figure"), Output("seas-acf", "figure"),
    Output("seas-x13-note", "children"), Output("seas-x13", "figure"),
    Input("seas-series", "value"), Input("seas-measure", "value"),
)
def seasonality(label, measure):
    if not label:
        e = charts.empty("Download a series for this measure first.")
        return "", e, e, e, "", e
    series = _measure_series(label, measure)
    strength = svc.seasonal_strength(series)
    rep = svc.stationarity_report(series)
    verdict = rep.get("verdict", "—")
    sub = f"recommended d = {rep['recommended_d']}" if "recommended_d" in rep else rep.get("error", "")
    summary = dbc.Row([
        _metric("Seasonal strength", f"{strength:.2f}" if strength is not None else "—",
                "0 = none, 1 = strong"),
        _metric("Stationarity (ADF+KPSS)", verdict, sub),
        _metric("X-13 binary", "available" if svc.x13_available() else "not installed"),
    ])
    adj = svc.x13_adjustment(series)
    note = dbc.Alert(f"Method: {adj.method} — {adj.note}",
                     color="success" if adj.method.startswith("X-13") else "info")
    return (summary, charts.stl(svc.stl_decomposition(series)),
            charts.seasonal_pattern(svc.seasonal_pattern(series)),
            charts.acf_pacf(svc.autocorrelation(series)),
            note, charts.seasonal_adjustment(adj))


@callback(
    Output("seas-sarima-metrics", "children"), Output("seas-sarima", "figure"),
    Output("seas-sarima-resid", "children"),
    Input("sar-btn", "n_clicks"),
    State("seas-series", "value"), State("seas-measure", "value"), State("sar-auto", "value"),
    State("sar-p", "value"), State("sar-d", "value"), State("sar-q", "value"),
    State("sar-P", "value"), State("sar-D", "value"), State("sar-Q", "value"),
    State("sar-h", "value"),
    prevent_initial_call=True,
)
def sarima(_n, label, measure, auto_val, p, d, q, P, D, Q, horizon):
    if not label:
        return dbc.Alert("Pick a series.", color="warning"), charts.empty(), ""
    is_rate = measure == svc.RATE
    unit = "Annual rate (%)" if is_rate else "Index level (2015 = 100)"
    auto = bool(auto_val) and "auto" in auto_val
    series = _measure_series(label, measure)
    result = svc.sarima_forecast(series, order=(int(p), int(d), int(q)),
                                 seasonal_order=(int(P), int(D), int(Q), 12),
                                 horizon=int(horizon), auto=auto)
    if "error" in result.metrics:
        return dbc.Alert(result.metrics["error"], color="warning"), charts.empty(), ""
    nxt, prev = result.forecast.iloc[0], result.history.iloc[-1]
    ud = "pp" if is_rate else "pts"
    cards = [
        _metric("AIC", f"{result.aic:.1f}"),
        _metric("Holdout MAE", f"{result.holdout_mae:.2f} {ud}" if result.holdout_mae is not None else "—"),
        _metric("Next value", f"{nxt:.2f}%" if is_rate else f"{nxt:.1f}", f"{nxt - prev:+.2f} {ud}"),
    ]
    metrics = html.Div([
        html.Div(f"Orders selected by AIC: {result.metrics['selected_order']}",
                 className="small text-muted mb-1") if "selected_order" in result.metrics else html.Div(),
        dbc.Row(cards),
    ])

    # Residual diagnostics.
    lb = result.ljung_box
    resid_block = []
    if not lb.empty:
        ok = bool(lb["white_noise"].all())
        resid_block.append(dbc.Alert(
            "Residuals resemble white noise — model is adequate." if ok else
            "Residual autocorrelation detected — try other orders.",
            color="success" if ok else "warning", className="mt-2"))
        resid_block.append(_table(lb))
    resid_block.append(dbc.Row([
        dbc.Col(dcc.Graph(figure=charts.residual_acf(result.resid)), md=6),
        dbc.Col(dcc.Graph(figure=charts.residual_plot(result.resid)), md=6),
    ]))
    return metrics, charts.sarima_forecast(result, unit=unit), html.Div(resid_block)


# --------------------------------------------------------------------------- #
# Forecasting
# --------------------------------------------------------------------------- #
@callback(
    Output("fc-metrics", "children"), Output("fc-graph", "figure"),
    Output("fc-importance", "figure"), Output("fc-table", "children"),
    Input("fc-btn", "n_clicks"),
    State("fc-series", "value"), State("fc-model", "value"), State("fc-horizon", "value"),
    State("fc-test", "value"), State("fc-lags", "value"),
    prevent_initial_call=True,
)
def forecast(_n, label, model, horizon, test, lags):
    if not label:
        return dbc.Alert("Pick a series.", color="warning"), charts.empty(), charts.empty(), ""
    series = _rate_series(label)
    result = svc.run_forecast(series, model, horizon=horizon, lags=lags or None, test_size=test)
    if "error" in result.metrics:
        return dbc.Alert(result.metrics["error"], color="warning"), charts.empty(), charts.empty(), ""

    nxt = result.forecast.iloc[0]
    m = result.metrics
    metrics = dbc.Row([
        _metric("Backtest MAE", f"{m['MAE']:.2f} pp"),
        _metric("Backtest RMSE", f"{m['RMSE']:.2f} pp"),
        _metric("MASE", f"{m['MASE']:.2f}", "beats naive" if m["MASE"] < 1 else "worse than naive"),
        _metric("Next print", f"{nxt:.2f}%", f"{nxt - result.history.iloc[-1]:+.2f} pp"),
    ])
    fc_df = result.forecast.rename("forecast (%)").round(2).to_frame()
    fc_df.insert(0, "month", fc_df.index.strftime("%Y-%m"))
    if not result.ci_lower.empty:
        fc_df["low"] = result.ci_lower.round(2).values
        fc_df["high"] = result.ci_upper.round(2).values
    return (metrics, charts.forecast(result),
            charts.feature_importance(result.feature_importance), _table(fc_df))


@callback(
    Output("fc-compare", "children"), Output("fc-compare-graph", "figure"),
    Input("fc-compare-btn", "n_clicks"),
    State("fc-series", "value"), State("fc-test", "value"), State("fc-lags", "value"),
    prevent_initial_call=True,
)
def compare(_n, label, test, lags):
    if not label:
        return dbc.Alert("Pick a series.", color="warning"), charts.empty()
    board = svc.compare_models(_rate_series(label), lags=lags or None, test_size=test)
    if board.empty:
        return dbc.Alert("Not enough history to backtest.", color="warning"), charts.empty()
    best = board.iloc[0]
    panel = html.Div([html.H6("Model bake-off (ranked by MASE)"), _table(board),
                      dbc.Alert(f"Best by MASE: {best['Model']} ({best['MASE']:.2f})", color="success")])
    return panel, charts.backtest_scores(board)


# Minimal markdown -> html for the narrative bullets (bold **...**).
def _md(text: str):
    parts = text.split("**")
    out = []
    for i, p in enumerate(parts):
        out.append(html.B(p) if i % 2 == 1 else p)
    return out


# --------------------------------------------------------------------------- #
# Inflation Swaps (quant)
# --------------------------------------------------------------------------- #
def _curve_from_rows(rows):
    """Editable-table rows [{tenor, rate}] -> a ZC swap curve (fractions)."""
    tenors = [r.get("tenor") for r in (rows or [])]
    rates = [r.get("rate") for r in (rows or [])]
    return svc.build_zc_curve(tenors, rates)


@callback(
    Output("swap-curve-graph", "figure"),
    Input("swap-curve", "data"),
)
def swap_curve_chart(rows):
    curve = _curve_from_rows(rows)
    if curve.empty:
        return charts.empty("Enter a swap curve to price.")
    return charts.zc_swap_curve(curve, svc.zc_forward_curve(curve))


@callback(
    Output("swap-metrics", "children"), Output("swap-proj-graph", "figure"),
    Output("swap-curve-table", "children"),
    Input("swap-price-btn", "n_clicks"),
    State("swap-curve", "data"),
    State("swap-notional", "value"), State("swap-maturity", "value"),
    State("swap-fixed", "value"), State("swap-disc", "value"), State("swap-side", "value"),
    prevent_initial_call=True,
)
def price_swap(_n, rows, notional, maturity, fixed_pct, disc_pct, side):
    curve = _curve_from_rows(rows)
    if curve.empty or not maturity:
        return dbc.Alert("Enter a curve and a maturity.", color="warning"), charts.empty(), ""
    base = svc.latest_hicp_index("U2")
    res = svc.price_zc_swap(
        curve, maturity=float(maturity), fixed_rate=float(fixed_pct or 0) / 100.0,
        notional=float(notional or 0), discount_rate=float(disc_pct or 0) / 100.0,
        receive_inflation=(side == "receive"), base_index=base["value"],
    )
    cards = dbc.Row([
        _metric("Fair rate b(T)", f"{res['fair_rate'] * 100:.3f}%",
                f"vs K = {float(fixed_pct or 0):.2f}%"),
        _metric("NPV", f"{res['npv']:,.0f}", "receive infl." if side == "receive" else "pay infl."),
        _metric("Projected index", f"{res['projected_index']:.1f}",
                f"ratio {res['projected_ratio']:.4f}"),
        _metric("Inflation PV01", f"{res['pv01']:,.0f}", "per 1bp on b(T)"),
    ])
    note = html.Div(
        f"Base HICP index = {base['value']:.1f}"
        + (f" ({base['date']:%b %Y})" if base["date"] is not None else " (default)")
        + f"; discount factor P(0,T) = {res['discount_factor']:.4f}.",
        className="small text-muted mt-2")
    path = svc.zc_projected_index_path(curve, float(maturity), base_index=base["value"])
    table = html.Div([html.H6("Curve detail", className="mt-3"),
                      _table(svc.zc_curve_table(curve))])
    return html.Div([cards, note]), charts.projected_index(path, base_index=base["value"]), table


@callback(
    Output("swap-curve", "data"), Output("swap-status", "children"),
    Input("swap-bbg-btn", "n_clicks"),
    prevent_initial_call=True,
)
def load_bloomberg_curve(_n):
    curve, msg = svc.bloomberg_zc_curve()
    if curve.empty:
        return no_update, msg
    rows = [{"tenor": int(t) if float(t).is_integer() else t, "rate": round(b * 100, 3)}
            for t, b in curve.items()]
    return rows, msg


# --------------------------------------------------------------------------- #
# Data Loader — retrieve all HICP components + weights
# --------------------------------------------------------------------------- #
@callback(
    Output("load-all-status", "children"),
    Input("load-all-btn", "n_clicks"),
    State("load-areas", "value"),
    prevent_initial_call=True,
)
def retrieve_all(_n, areas):
    if not areas:
        return dbc.Alert("Select at least one reference area above.", color="warning")
    recs = []
    for a in areas:
        recs += svc.download_all_components(a)
    df = pd.DataFrame(recs)
    saved = int((df["status"] == "saved").sum())
    return html.Div([
        dbc.Alert(f"Retrieved {saved}/{len(df)} series + weights for {', '.join(areas)}.",
                  color="success"),
        _table(df),
    ])


# --------------------------------------------------------------------------- #
# ECAN — HICP component breakdown
# --------------------------------------------------------------------------- #
@callback(
    Output("ecan-summary", "children"), Output("ecan-treemap", "figure"),
    Output("ecan-contrib", "figure"), Output("ecan-table", "children"),
    Input("ecan-area", "value"), Input("ecan-scheme", "value"),
)
def ecan_breakdown(area, scheme):
    empty = charts.empty("Retrieve all components + weights in the Data Loader first.")
    if not area:
        return "", empty, empty, ""
    table, rec = svc.hicp_breakdown(area, scheme=scheme)
    if table.empty:
        msg = dbc.Alert(
            "No component weights/rates for this area yet. Use 'Retrieve all components "
            "+ weights' in the Data Loader.", color="info")
        return msg, empty, empty, ""
    cards = dbc.Row([
        _metric("Headline", f"{rec.get('headline', float('nan')):.2f}%"),
        _metric("Sum of contributions", f"{rec.get('sum_contributions', float('nan')):.2f} pp",
                f"gap {rec.get('gap')} pp" if rec.get("gap") is not None else ""),
        _metric("Components", f"{len(table)}", f"weights sum {rec.get('total_weight', 0):.0f}%"),
    ])
    return (cards, charts.weight_treemap(table), charts.contribution_bar(table),
            html.Div([html.H6("Breakdown table", className="mt-3"), _table(table)]))

