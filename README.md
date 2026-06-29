# European Inflation Explorer

A trader's workbench for **euro-area / EU HICP inflation**, built on live data
from the [ECB Data Portal API](https://data.ecb.europa.eu/help/api/overview)
(`ICP` / HICP dataflow).

The front-end is a **Dash** app on top of a fully decoupled core: it talks to
the core *only* through the `inflation.service` facade and renders Plotly figures
from the shared `charts.py`. No business logic or chart code lives in the UI.

> A Streamlit front-end used to ship alongside Dash. It has been **retired** —
> its files remain under `streamlit_app/` for reference but are unmaintained and
> not installed by default (see the note in `requirements.txt`).

## Architecture

```
inflation/                 ← CORE (no UI / no plotting dependencies)
  service.py               ← the ONLY entry point the front-end imports
  config.py                ← series catalog (areas, components, measures)
  ecb_client.py            ← ECB Data Portal REST client (retries + logging, basket weights)
  data_loader.py           ← CSV persistence, tidy/wide panel builders
  analysis/                ← economist · statistician · seasonality · data_scientist (pure fns)
  models/forecasting.py    ← feature engineering, backtest, recursive forecast

charts.py                  ← Plotly figure builders (framework-agnostic)
guide.py · maths.py        ← guide + methodology content (English)

dash_app/                  ← FRONT-END (Dash + dash-bootstrap-components)
  app.py · layout.py · callbacks.py

streamlit_app/             ← retired Streamlit front-end (kept for reference, unmaintained)
inflation_forecast.py      ← headless forecasting CLI (also via service)
data/                      ← downloaded CSVs (created on first download)
```

The dependency arrows only ever point **inward**: front-end → `service` → core.

## Install

```bash
pip install -r requirements.txt
```

## Run

**Dash** (open http://127.0.0.1:8050):
```bash
python dash_app/app.py
```

**CLI:**
```bash
python inflation_forecast.py --area U2 --item XEF000 --model "Random Forest"
python inflation_forecast.py --list
```

## Tabs

1. **Data Loader** — pick areas + components + measures, fetch from the ECB, save
   one CSV per series in `data/` (e.g. `ICP.M.U2.N.000000.4.ANR.csv`).
2. **Visualization** — view inflation as **annual rate of change** or **index
   level** (two sub-tabs / a measure toggle), with KPI cards, the ECB 2% target
   line, and month-over-month momentum.
3. **Decomposition** — core vs headline gap, component snapshot, contributions to
   headline (using live ECB basket weights), and a data-driven narrative.
4. **Seasonality** — understand the seasonal dynamic: STL decomposition, the
   average seasonal pattern by calendar month, ACF/PACF (seasonal lags),
   **X-13ARIMA-SEATS** seasonal adjustment, and a **SARIMA** model with forecast +
   95% confidence band.
5. **Forecasting** — train Ridge / Linear / Random Forest / Gradient Boosting,
   walk-forward backtest (MAE/RMSE), recursive multi-step projection, feature
   importance, and a model bake-off.
6. **Guide** — pedagogical content (in French): overview, glossary, and per-tab
   help. The same content also appears as a collapsible help box at the top of
   each tab. All text lives in the shared `guide.py`.

### X-13ARIMA-SEATS

`statsmodels` wraps the US Census Bureau `x13as` binary, which is **not**
pip-installable. The Seasonality tab runs the genuine method when the binary is
available and otherwise falls back to an STL-based adjustment (clearly labelled).
To enable the official method: download X-13ARIMA-SEATS from the Census Bureau,
unzip it, and set the `X13PATH` environment variable to the folder containing
`x13as` / `x13as.exe`.

## Robustness & "the maths behind it"

The time-series analysis goes beyond a single test / fixed model:
- **Stationarity**: ADF **and** KPSS, combined into one verdict + a recommended
  differencing order `d`.
- **SARIMA**: automatic order selection by AIC, plus **residual diagnostics**
  (Ljung-Box white-noise test + residual ACF) to check model adequacy.
- **ML forecasting**: walk-forward **prediction intervals**, **seasonal-naive /
  naive baselines**, and **MASE / sMAPE** alongside MAE/RMSE (MASE < 1 ⇒ beats naive).

Every method has a **"Methodology"** expander (a short summary, the actual LaTeX
formulas, then an exhaustive treatment), and the Guide tab collects them all in a
**Methodology** section. All this content lives in `maths.py` (rendered via
`dcc.Markdown(mathjax=True)`).

## Notes

- Official HICP inflation is published **monthly**; everything works at monthly
  granularity. The backtest reuses the forecast feature pipeline, so its MAE/RMSE
  (in pp) is an honest estimate of forecast error.
- Contributions are an approximation: `basket weight × component annual rate`.
