"""Dash layout: navbar + five tabs of controls and graph placeholders.

Series dropdown options that depend on downloaded data start empty and are
populated by callbacks (see ``callbacks.py``) when a tab becomes active.
"""

from __future__ import annotations

import _bootstrap  # noqa: F401
import dash_bootstrap_components as dbc
import guide
import maths
from dash import dash_table, dcc, html

from inflation import service as svc

CARD = {"className": "shadow-sm border-0 mb-3"}


def _cat_options(catalog: dict) -> list[dict]:
    return [{"label": f"{v}", "value": k} for k, v in catalog.items()]


def help_block(key: str):
    """Aide contextuelle repliée en haut d'un onglet."""
    h = guide.tab_help(key)
    if not h:
        return html.Div()
    return dbc.Accordion(
        dbc.AccordionItem(dcc.Markdown(h["body"]), title=h["title"]),
        start_collapsed=True, flush=True, className="mb-3",
    )


def _maths_markdown(m: dict) -> str:
    """Assemble one method's methodology content as a single MathJax markdown string.

    Order: Summary -> key display formulas -> Detailed treatment -> References.
    """
    parts = []
    if m.get("summary"):
        parts += ["**Summary**", m["summary"], ""]
    for formula in m.get("formulas", []):
        parts.append(f"$$ {formula} $$")
    if m.get("details"):
        parts += ["", "**Detailed treatment**", m["details"]]
    if m.get("refs"):
        parts += ["", f"_References: {m['refs']}_"]
    return "\n".join(parts)


def maths_block(key: str):
    """Collapsible "Methodology" panel for one method (MathJax-rendered)."""
    m = maths.method(key)
    if not m:
        return html.Div()
    return dbc.Accordion(
        dbc.AccordionItem(dcc.Markdown(_maths_markdown(m), mathjax=True),
                          title=f"Methodology — {m['title']}"),
        start_collapsed=True, flush=True, className="mb-3",
    )


def navbar() -> dbc.Navbar:
    return dbc.Navbar(
        dbc.Container(
            [
                dbc.NavbarBrand("European Inflation Explorer", className="fw-bold"),
                html.Span("Euro-area & EU HICP · live ECB data", className="text-white-50 small ms-2"),
            ]
        ),
        color="primary", dark=True, className="mb-4 shadow-sm",
    )


# --------------------------------------------------------------------------- #
# Tab builders
# --------------------------------------------------------------------------- #
def tab_loader() -> dbc.Tab:
    body = dbc.Card(dbc.CardBody([
        html.H5("Download ECB inflation series", className="card-title"),
        help_block("loader"),
        html.P(f"Files are saved as CSV into {svc.data_dir_name()}/.", className="text-muted small"),
        dbc.Row([
            dbc.Col([
                dbc.Label("Reference area(s)"),
                dcc.Dropdown(id="load-areas", multi=True, value=["U2"],
                             options=_cat_options(svc.reference_areas())),
                dbc.Label("Component(s)", className="mt-2"),
                dcc.Dropdown(id="load-items", multi=True,
                             value=[svc.HEADLINE_ITEM, svc.CORE_ITEM, *svc.DECOMPOSITION_ITEMS],
                             options=_cat_options(svc.components())),
            ], md=6),
            dbc.Col([
                dbc.Label("Measure(s)"),
                dcc.Dropdown(id="load-measures", multi=True, value=[svc.RATE, svc.INDEX],
                             options=_cat_options(svc.measures())),
                dbc.Label("Start period (year or YYYY-MM)", className="mt-2"),
                dbc.Input(id="load-start", value=svc.default_start(), type="text"),
            ], md=6),
        ]),
        dbc.Button("Fetch & save", id="load-btn", color="primary", className="mt-3"),
        dcc.Loading(html.Div(id="load-status", className="mt-3")),
        html.Hr(),
        html.H6("All HICP components & weights"),
        html.P("One click: download every COICOP component (annual rate + index level) and "
               "the full set of basket weights for the reference area(s) selected above. "
               "Required for the ECAN breakdown tab.", className="text-muted small"),
        dbc.Button("Retrieve all components + weights", id="load-all-btn",
                   color="success", outline=True),
        dcc.Loading(html.Div(id="load-all-status", className="mt-2")),
        html.Hr(),
        html.H6("Saved series"),
        html.Div(id="load-inventory"),
    ]), **CARD)
    return dbc.Tab(body, label="Data Loader", tab_id="loader")


def tab_visualization() -> dbc.Tab:
    body = dbc.Card(dbc.CardBody([
        html.H5("Visualization", className="card-title"),
        help_block("visualization"),
        dbc.Row([
            dbc.Col([
                dbc.Label("Measure"),
                dbc.RadioItems(
                    id="viz-measure",
                    options=[{"label": " Annual rate of change", "value": svc.RATE},
                             {"label": " Index level (2015 = 100)", "value": svc.INDEX}],
                    value=svc.RATE, inline=True,
                ),
            ], md=5),
            dbc.Col([
                dbc.Label("Lookback"),
                dcc.Dropdown(id="viz-lookback", clearable=False, value=3,
                             options=[{"label": "1 year", "value": 1}, {"label": "3 years", "value": 3},
                                      {"label": "5 years", "value": 5}, {"label": "All", "value": 0}]),
            ], md=3),
        ]),
        dbc.Label("Series", className="mt-2"),
        dcc.Dropdown(id="viz-series", multi=True),
        dcc.Loading(dcc.Graph(id="viz-line")),
        dcc.Loading(dcc.Graph(id="viz-mom")),
    ]), **CARD)
    return dbc.Tab(body, label="Visualization", tab_id="viz")


def tab_decomposition() -> dbc.Tab:
    body = dbc.Card(dbc.CardBody([
        html.H5("Inflation decomposition", className="card-title"),
        help_block("decomposition"),
        dbc.Row(dbc.Col([dbc.Label("Reference area"),
                         dcc.Dropdown(id="dec-area", clearable=False)], md=4)),
        dcc.Loading(html.Div(id="dec-narrative", className="mt-3")),
        html.Div(id="dec-snapshot", className="mt-2"),
        dcc.Loading(dcc.Graph(id="dec-cvh")),
        dbc.Button("Compute contributions (fetch weights)", id="dec-contrib-btn",
                   color="secondary", outline=True, className="mb-2"),
        dcc.Loading([html.Div(id="dec-weights", className="small text-muted"),
                     dcc.Graph(id="dec-contrib")]),
        maths_block("contributions"),
    ]), **CARD)
    return dbc.Tab(body, label="Decomposition", tab_id="dec")


def _order_input(id_: str, value: int, max_: int = 5):
    return dbc.Col([dbc.Label(id_.split("-")[-1]),
                    dbc.Input(id=id_, type="number", min=0, max=max_, step=1, value=value)],
                   width="auto")


def tab_seasonality() -> dbc.Tab:
    body = dbc.Card(dbc.CardBody([
        html.H5("Inflation seasonality", className="card-title"),
        html.P("How the calendar drives the print — and how to model it out.",
               className="text-muted small"),
        help_block("seasonality"),
        dbc.Alert(
            "Seasonality lives in the index level: the year-over-year annual rate already "
            "nets out seasonality. Use Index level to study it; switch to the rate to model it directly.",
            color="light", className="small border"),
        dbc.Row([
            dbc.Col([dbc.Label("Measure"),
                     dbc.RadioItems(id="seas-measure", inline=True, value=svc.INDEX,
                                    options=[{"label": " Index level", "value": svc.INDEX},
                                             {"label": " Annual rate", "value": svc.RATE}])], md=5),
            dbc.Col([dbc.Label("Series"), dcc.Dropdown(id="seas-series", clearable=False)], md=5),
        ]),
        dcc.Loading(html.Div(id="seas-summary", className="mt-3")),
        maths_block("adf"), maths_block("kpss"),
        html.H6("STL decomposition", className="mt-2"),
        dcc.Loading(dcc.Graph(id="seas-stl")),
        maths_block("stl"),
        html.H6("Average seasonal pattern by calendar month"),
        dcc.Loading(dcc.Graph(id="seas-pattern")),
        maths_block("seasonal_strength"),
        html.H6("Autocorrelation (ACF / PACF) — watch lags 12 / 24"),
        dcc.Loading(dcc.Graph(id="seas-acf")),
        maths_block("acf_pacf"),
        html.H6("X-13ARIMA-SEATS seasonal adjustment"),
        dcc.Loading([html.Div(id="seas-x13-note", className="small"), dcc.Graph(id="seas-x13")]),
        maths_block("x13"),
        html.Hr(),
        html.H6("SARIMA model — SARIMA(p,d,q)(P,D,Q,12)"),
        dbc.Checklist(id="sar-auto", switch=True, value=["auto"],
                      options=[{"label": " Automatic order selection (AIC)", "value": "auto"}],
                      className="mb-2"),
        dbc.Row([
            _order_input("sar-p", 1), _order_input("sar-d", 1, 2), _order_input("sar-q", 1),
            _order_input("sar-P", 1, 3), _order_input("sar-D", 1, 2), _order_input("sar-Q", 1, 3),
            dbc.Col([dbc.Label("Horizon"),
                     dbc.Input(id="sar-h", type="number", min=1, max=24, step=1, value=12)],
                    width="auto"),
        ], className="g-2 align-items-end"),
        dbc.Button("Fit SARIMA & forecast", id="sar-btn", color="primary", className="mt-3"),
        dcc.Loading(html.Div(id="seas-sarima-metrics", className="mt-3")),
        dcc.Loading(dcc.Graph(id="seas-sarima")),
        dcc.Loading(html.Div(id="seas-sarima-resid")),
        maths_block("sarima"), maths_block("ljung_box"),
    ]), **CARD)
    return dbc.Tab(body, label="Seasonality", tab_id="seas")


def tab_forecasting() -> dbc.Tab:
    body = dbc.Card(dbc.CardBody([
        html.H5("Machine-learning forecasting", className="card-title"),
        help_block("forecasting"),
        dbc.Row([
            dbc.Col([dbc.Label("Series"), dcc.Dropdown(id="fc-series", clearable=False)], md=4),
            dbc.Col([dbc.Label("Model"),
                     dcc.Dropdown(id="fc-model", clearable=False, value=svc.forecast_models()[0],
                                  options=[{"label": m, "value": m} for m in svc.forecast_models()])], md=4),
            dbc.Col([dbc.Label("Horizon (months)"),
                     dcc.Slider(id="fc-horizon", min=1, max=24, step=1, value=12,
                                marks={1: "1", 12: "12", 24: "24"})], md=4),
        ]),
        dbc.Row([
            dbc.Col([dbc.Label("Backtest window (months)"),
                     dcc.Slider(id="fc-test", min=6, max=36, step=1, value=12,
                                marks={6: "6", 12: "12", 24: "24", 36: "36"})], md=6),
            dbc.Col([dbc.Label("Lag features"),
                     dcc.Dropdown(id="fc-lags", multi=True, value=[1, 2, 3, 6, 12],
                                  options=[{"label": str(l), "value": l}
                                           for l in [1, 2, 3, 6, 9, 12, 18, 24]])], md=6),
        ]),
        dbc.Button("Train & forecast", id="fc-btn", color="primary", className="mt-3"),
        dbc.Button("Compare all models", id="fc-compare-btn", color="secondary",
                   outline=True, className="mt-3 ms-2"),
        dcc.Loading(html.Div(id="fc-metrics", className="mt-3")),
        dcc.Loading(dcc.Graph(id="fc-graph")),
        dbc.Row([
            dbc.Col(dcc.Loading(dcc.Graph(id="fc-importance")), md=6),
            dbc.Col(dcc.Loading(html.Div(id="fc-table")), md=6),
        ]),
        maths_block("ml_features"), maths_block("backtest"), maths_block("prediction_intervals"),
        dcc.Loading(html.Div(id="fc-compare")),
        dcc.Loading(dcc.Graph(id="fc-compare-graph")),
        maths_block("metrics"),
    ]), **CARD)
    return dbc.Tab(body, label="Forecasting", tab_id="fc")


def _default_curve_rows():
    curve = svc.default_zc_curve()  # fractions
    return [{"tenor": int(t) if float(t).is_integer() else t, "rate": round(b * 100, 3)}
            for t, b in curve.items()]


def tab_swaps() -> dbc.Tab:
    body = dbc.Card(dbc.CardBody([
        html.H5("Zero-coupon inflation swap pricer", className="card-title"),
        help_block("swaps"),
        dbc.Row([
            dbc.Col([
                html.H6("ZC swap curve (EUR, HICP ex-tobacco)"),
                dash_table.DataTable(
                    id="swap-curve",
                    columns=[{"name": "Tenor (y)", "id": "tenor", "type": "numeric"},
                             {"name": "Rate (%)", "id": "rate", "type": "numeric", "editable": True}],
                    data=_default_curve_rows(),
                    editable=True, style_as_list_view=True,
                    style_cell={"fontFamily": "Inter, Segoe UI, sans-serif", "fontSize": 13, "padding": "4px 8px"},
                    style_header={"fontWeight": "600", "backgroundColor": "#f1f5f9"},
                ),
                dbc.Button("Load live curve (Bloomberg)", id="swap-bbg-btn",
                           color="secondary", outline=True, size="sm", className="mt-2"),
                html.Div(id="swap-status", className="small text-muted mt-2"),
            ], md=5),
            dbc.Col([
                html.H6("Trade"),
                dbc.Row([
                    dbc.Col([dbc.Label("Notional"),
                             dbc.Input(id="swap-notional", type="number", value=1_000_000, step=100_000)], md=6),
                    dbc.Col([dbc.Label("Maturity (y)"),
                             dbc.Input(id="swap-maturity", type="number", value=10, min=1, max=30, step=1)], md=6),
                ], className="g-2"),
                dbc.Row([
                    dbc.Col([dbc.Label("Fixed rate K (%)"),
                             dbc.Input(id="swap-fixed", type="number", value=2.0, step=0.05)], md=6),
                    dbc.Col([dbc.Label("Discount rate (%)"),
                             dbc.Input(id="swap-disc", type="number", value=2.5, step=0.1)], md=6),
                ], className="g-2"),
                dbc.Label("Side", className="mt-2"),
                dbc.RadioItems(id="swap-side", inline=True, value="receive",
                               options=[{"label": " Receive inflation", "value": "receive"},
                                        {"label": " Pay inflation", "value": "pay"}]),
                dbc.Button("Price swap", id="swap-price-btn", color="primary", className="mt-3"),
            ], md=7),
        ]),
        dcc.Loading(html.Div(id="swap-metrics", className="mt-3")),
        dbc.Row([
            dbc.Col(dcc.Loading(dcc.Graph(id="swap-curve-graph")), md=6),
            dbc.Col(dcc.Loading(dcc.Graph(id="swap-proj-graph")), md=6),
        ]),
        dcc.Loading(html.Div(id="swap-curve-table")),
        maths_block("zc_inflation_swap"),
    ]), **CARD)
    return dbc.Tab(body, label="Inflation Swaps", tab_id="swaps")


def tab_ecan() -> dbc.Tab:
    body = dbc.Card(dbc.CardBody([
        html.H5("ECAN — HICP component breakdown", className="card-title"),
        help_block("ecan"),
        dbc.Row([
            dbc.Col([dbc.Label("Reference area"),
                     dcc.Dropdown(id="ecan-area", clearable=False)], md=4),
            dbc.Col([dbc.Label("Breakdown"),
                     dbc.RadioItems(id="ecan-scheme", inline=True, value="coicop",
                                    options=[{"label": " COICOP divisions (12)", "value": "coicop"},
                                             {"label": " Economic (energy/food/goods/services)", "value": "economic"}])], md=8),
        ]),
        dcc.Loading(html.Div(id="ecan-summary", className="mt-3")),
        dbc.Row([
            dbc.Col(dcc.Loading(dcc.Graph(id="ecan-treemap")), md=6),
            dbc.Col(dcc.Loading(dcc.Graph(id="ecan-contrib")), md=6),
        ]),
        dcc.Loading(html.Div(id="ecan-table")),
        maths_block("contributions"),
    ]), **CARD)
    return dbc.Tab(body, label="Components (ECAN)", tab_id="ecan")


def tab_guide() -> dbc.Tab:
    glossary = dbc.Accordion(
        [dbc.AccordionItem(dcc.Markdown(d), title=t) for t, d in guide.GLOSSARY],
        start_collapsed=True, flush=True,
    )
    per_tab = dbc.Accordion(
        [dbc.AccordionItem(dcc.Markdown(guide.tab_help(k)["body"]),
                           title=guide.tab_help(k)["title"])
         for k in ["loader", "visualization", "decomposition", "seasonality", "forecasting", "swaps", "ecan"]],
        start_collapsed=True, flush=True,
    )
    formulas = dbc.Accordion(
        [dbc.AccordionItem(dcc.Markdown(_maths_markdown(maths.method(k)), mathjax=True),
                           title=maths.method(k)["title"])
         for k in maths.ALL_KEYS],
        start_collapsed=True, flush=True,
    )
    body = dbc.Card(dbc.CardBody([
        dcc.Markdown(guide.OVERVIEW),
        html.Hr(),
        html.H5("Glossary"),
        glossary,
        html.Hr(),
        html.H5("Per-tab help"),
        per_tab,
        html.Hr(),
        html.H5("Methodology"),
        formulas,
    ]), **CARD)
    return dbc.Tab(body, label="Guide", tab_id="guide")


def serve_layout() -> html.Div:
    return html.Div([
        navbar(),
        dbc.Container([
            dbc.Tabs(
                [tab_loader(), tab_visualization(), tab_decomposition(),
                 tab_seasonality(), tab_forecasting(), tab_swaps(), tab_ecan(), tab_guide()],
                id="tabs", active_tab="loader",
            ),
            html.Footer("Source: ECB Data Portal — ICP / HICP dataflow.",
                        className="text-muted small text-center my-4"),
        ], fluid=False),
    ])
