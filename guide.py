"""User guide content for the application (Markdown text, no UI dependency).

Rendered by the Dash front-end: the Guide tab (overview + glossary + per-tab
help) and the collapsible help panel at the top of each tab.
"""

from __future__ import annotations

# --------------------------------------------------------------------------- #
# Overview
# --------------------------------------------------------------------------- #
OVERVIEW = """
## About this application

A workbench to track and understand **euro-area / EU inflation**, built on
official data from the **ECB** (Data Portal, `ICP` flow = HICP, the Harmonised
Index of Consumer Prices).

**Two ways to look at a series:**
- **Annual rate of change (%)** — the 12-month change. This is "inflation" in
  the everyday sense (e.g. "inflation is at 2.1%").
- **Index level** (2015 = 100) — the price level itself. This is the raw series
  that carries the **seasonal** pattern.

**The six tabs:**
1. **Data Loader** — download ECB series (saved as CSV).
2. **Visualization** — view series as an annual rate or an index level.
3. **Decomposition** — core vs headline, contributions of the components.
4. **Seasonality** — understand and model the seasonal dynamics.
5. **Forecasting** — project with machine-learning models.
6. **Guide** — this page: concepts, glossary, methodology.

**Note for a trader:** the market watches the *headline* over the short run, but
the ECB steers policy on the *core* measure. The gap between the two, and the
share coming from energy/food, explain most inflation surprises.
"""

# --------------------------------------------------------------------------- #
# Glossary: (term, definition)
# --------------------------------------------------------------------------- #
GLOSSARY: list[tuple[str, str]] = [
    ("HICP",
     "Harmonised Index of Consumer Prices: the official measure of inflation in "
     "the EU, computed by Eurostat with a method common to all countries (hence "
     "comparable across them)."),
    ("Annual rate (ANR)",
     "Percentage change of the index over 12 months (year-on-year). This is the "
     "monthly inflation figure that is published. A 12-month change mechanically "
     "removes seasonality."),
    ("Index level (INX)",
     "The level of the price index, base 2015 = 100. This is where seasonality "
     "lives (sales periods, energy, etc.)."),
    ("Headline",
     "All-items inflation (`000000`). Volatile because it includes energy and food."),
    ("Core",
     "Inflation excluding energy and food (`XEF000`). More stable ('sticky'), it "
     "is the cleaner signal of the underlying trend the ECB watches."),
    ("Energy / Food / NEIG / Services",
     "The four broad components that decompose the headline: energy, food "
     "(incl. alcohol & tobacco), non-energy industrial goods (NEIG) and services."),
    ("Contribution (pp)",
     "A component's contribution to headline inflation, approximately its basket "
     "weight times its own annual rate. Expressed in percentage points (pp). The "
     "contributions sum to roughly the headline rate."),
    ("Percentage point (pp)",
     "The difference between two percentages. Going from 2% to 2.5% is +0.5 pp "
     "(not +0.5%)."),
    ("ECB target (2%)",
     "The ECB's medium-term inflation objective. The dashed line on the rate charts."),
    ("Seasonal adjustment",
     "Removing the recurring seasonal pattern (e.g. January sales) to read the "
     "underlying month-to-month trend."),
    ("Stationarity / ADF test",
     "A series is stationary if its properties (mean, variance) do not drift over "
     "time. The Augmented Dickey-Fuller test checks this: p-value < 0.05 implies "
     "stationary. Important for choosing a model's order of differencing."),
    ("STL",
     "Seasonal-Trend decomposition using Loess: splits a series into "
     "**trend + seasonal + remainder**."),
    ("ACF / PACF",
     "Autocorrelation (simple / partial): the correlation of a series with its "
     "own lags. Spikes at lags 12 and 24 reveal a yearly cycle."),
    ("Seasonal strength",
     "Hyndman's measure between 0 (no seasonality) and ~1 (strongly seasonal), "
     "computed from the STL decomposition."),
    ("X-13ARIMA-SEATS",
     "The reference seasonal-adjustment method (US Census Bureau), used by "
     "statistical agencies. statsmodels calls an external `x13as` binary; when it "
     "is absent, the app falls back to STL (and says so)."),
    ("SARIMA",
     "Seasonal ARIMA: SARIMA(p,d,q)(P,D,Q,s) with s = 12 for monthly data. It "
     "explicitly models the seasonal component and provides a confidence band."),
    ("KPSS test",
     "A stationarity test whose null hypothesis is *stationary* (the opposite of "
     "the ADF). p-value >= 0.05 implies stationary. Crossed with the ADF it "
     "resolves ambiguities (stationary, difference-stationary, or trend-stationary)."),
    ("Ljung-Box test",
     "Tests for the absence of autocorrelation in a model's residuals. p-value "
     ">= 0.05 implies the residuals are white noise, i.e. the model has captured "
     "the structure (it is adequate)."),
    ("Automatic order selection (AIC)",
     "Choosing a SARIMA's orders by minimising the Akaike Information Criterion "
     "(AIC), which rewards fit and penalises complexity, over a bounded grid."),
    ("Seasonal naive",
     "A benchmark forecast: 'the same month last year' (y_t = y_{t-12}). Any "
     "useful model must beat it."),
    ("Walk-forward backtest",
     "Honest evaluation: refit the model on the past only, predict the next "
     "month, then step forward. The resulting error estimates real forecast error."),
    ("MASE",
     "Mean absolute error scaled by that of the seasonal-naive benchmark. "
     "**MASE < 1 means the model beats the benchmark** — the key robustness check. "
     "Scale-free, so comparable across series."),
    ("sMAPE",
     "Symmetric mean absolute percentage error: expresses error in relative "
     "(percentage) terms, symmetric between over- and under-prediction."),
    ("Confidence / prediction interval (95%)",
     "A band (shaded area) that should contain the true value about 95% of the "
     "time. It widens with the forecast horizon. For the ML models it is estimated "
     "from the standard deviation of the backtest errors."),
    ("Zero-coupon inflation swap (ZCIS)",
     "A swap with a single exchange at maturity: the realised index ratio "
     "I(T)/I(t0)-1 against a compounded fixed rate (1+K)^T-1. The quoted fixed "
     "rate is the breakeven inflation to that maturity."),
    ("Breakeven inflation",
     "The fixed rate b(T) that makes a ZC inflation swap fair at inception, i.e. "
     "the market's risk-neutral annualised expected inflation to maturity T. The "
     "projected index is I(t0)*(1+b(T))^T."),
    ("EUSWI",
     "Bloomberg tickers for EUR zero-coupon inflation swap rates (HICP "
     "ex-tobacco): EUSWI1 ... EUSWI30 Curncy by tenor in years."),
    ("Inflation PV01",
     "The change in a swap's value for a 1 basis-point move in the breakeven "
     "curve — the inflation-rate sensitivity of the position."),
    ("COICOP",
     "The international classification of household consumption used by HICP. Its "
     "12 divisions (food, housing, transport, ...) form a mutually exclusive, "
     "exhaustive breakdown of the index whose weights sum to 100%."),
    ("Basket weight",
     "Each component's share of total household spending in the HICP basket, in "
     "per mille (summing to 1000) or percent. Updated annually by Eurostat; it "
     "scales how much a component's price change moves the headline."),
]

# --------------------------------------------------------------------------- #
# Per-tab help
# --------------------------------------------------------------------------- #
TAB_HELP: dict[str, dict[str, str]] = {
    "loader": {
        "title": "Understanding the Data Loader tab",
        "body": """
**Purpose:** fetch the ECB inflation series and save them as CSV in the `data/`
folder.

**How to:**
1. Choose one or more **reference areas** (Euro area, Germany, France, ...).
2. Choose the **components** (Headline, Core, Energy, Food, Goods, Services).
3. Choose the **measure(s)**: *Annual rate* and/or *Index level*.
4. Click **Fetch & save**.

**Note:** download **both measures**. The *annual rate* feeds the Decomposition
and Forecasting tabs; the *index level* is required for the Seasonality tab.
""",
    },
    "visualization": {
        "title": "Understanding the Visualization tab",
        "body": """
**Purpose:** view the chosen series either as an **annual rate (%)** or as an
**index level**.

**How to read it:**
- The **cards** show the latest value and the change versus the previous month.
- The dashed grey line is the **ECB 2% target** (annual rate only).
- The bottom chart is **momentum**: month-on-month change (in pp for the rate,
  in % for the index).
""",
    },
    "decomposition": {
        "title": "Understanding the Decomposition tab",
        "body": """
**Purpose:** see what *drives* the inflation figure.

**What you get:**
- **Core vs headline** and their gap (in pp). Headline > core means energy/food
  push prices up (often transitory); headline < core means underlying inflation
  is still high.
- **Contributions**: each component's share of the headline (approximately
  weight x rate). Basket weights are fetched live from the ECB.
- An **automatic commentary** summarising the situation.
""",
    },
    "seasonality": {
        "title": "Understanding the Seasonality tab",
        "body": """
**Purpose:** understand and model the **seasonal dynamics** of inflation.

**Important:** use the **index level**. The *annual rate* is a 12-month change
that mechanically removes seasonality (its seasonal strength is ~0).

**What you get:**
- **Seasonal strength** and a stationarity report (ADF + KPSS).
- **STL decomposition**: trend / seasonal / remainder.
- **Average seasonal pattern by month**: which months typically push prices up
  or down.
- **ACF / PACF**: spikes at lags 12/24 confirm a yearly cycle.
- **X-13ARIMA-SEATS**: seasonal adjustment (the official method when the binary
  is installed, otherwise an STL fallback — clearly labelled).
- **SARIMA**: a configurable seasonal model (p,d,q)(P,D,Q,12) with a forecast
  and a 95% confidence band.
""",
    },
    "forecasting": {
        "title": "Understanding the Forecasting tab",
        "body": """
**Purpose:** forecast inflation with **machine-learning** models.

**How it works:**
- The series is turned into **lag** features plus calendar seasonality.
- Models available: Ridge, linear regression, Random Forest, Gradient Boosting,
  plus naive baselines and SARIMA in the bake-off.
- **Walk-forward backtest**: the MAE/RMSE/MASE shown estimates real forecast error.
- **Forecast**: a month-by-month (recursive) projection with a prediction band.
- **Bake-off**: compares every model and ranks them by MASE.

**Note:** a univariate model on ~140 monthly points is a **baseline**, not a
crystal ball. To go further: add exogenous drivers (oil, EUR, wages, breakevens).
""",
    },
    "swaps": {
        "title": "Understanding the Inflation Swaps tab",
        "body": """
**Purpose:** price euro-area **zero-coupon (ZC) inflation swaps** from a
breakeven curve.

**How to:**
1. Edit the **ZC swap curve** (tenor in years, rate in %). It defaults to a
   sample EUR curve; if a Bloomberg terminal is connected, you can load the live
   EUSWI curve instead.
2. Set the trade: **notional**, **fixed rate K**, **maturity**, **discount
   rate**, and the **side** (receive or pay inflation).
3. Click **Price swap**.

**What you get:**
- The **fair rate** b(T) interpolated from the curve, the **NPV**, the
  **projected index ratio/level**, and the **inflation PV01**.
- The **curve chart** (ZC rate and 1-year forward inflation) and the
  **projected index path** anchored on the latest ECB HICP level.

**Note:** Bloomberg access needs `xbbg` + a terminal; without one the tab uses
the editable sample curve, so pricing always works offline.
""",
    },
    "ecan": {
        "title": "Understanding the Components (ECAN) tab",
        "body": """
**Purpose:** an ECAN-style breakdown of the whole index — every component with
its **basket weight**, its **annual rate**, and its **contribution** to headline
(weight x rate).

**How to:**
1. In the **Data Loader**, click **Retrieve all components + weights** for the
   area(s) you want (this downloads the 12 COICOP components and the weights).
2. Here, pick the **reference area** and the **breakdown**:
   - *COICOP divisions* (12 mutually exclusive components, weights sum to 100%);
   - *Economic* (energy / food / non-energy goods / services).

**What you get:**
- A **treemap** sized by weight and coloured by annual rate.
- A **contribution** bar chart (pp to headline).
- A sortable **table** (weight, rate, contribution) and a reconciliation line
  comparing the summed contributions with the published headline rate.
""",
    },
}


def tab_help(key: str) -> dict[str, str]:
    """Return {title, body} for a tab (or an empty dict if unknown)."""
    return TAB_HELP.get(key, {})
