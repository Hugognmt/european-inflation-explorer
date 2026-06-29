"""Methodology content for the application (Markdown text, no UI dependency).

Rendered by the Dash front-end's "Methodology" accordions and the Guide tab.

Each method is described by:
- ``title``    : short title
- ``summary``  : 2-4 sentences — what it is and why it matters
- ``formulas`` : list of raw LaTeX strings (no delimiters). Dash wraps them in
                 ``$$ ... $$`` and renders with ``dcc.Markdown(mathjax=True)``.
- ``details``  : an exhaustive, rigorous treatment (Markdown; may embed extra
                 inline ``$...$`` or display ``$$...$$`` math).
- ``refs``     : short references.

The audience has a mathematics background; ``details`` is written accordingly
(definitions, model assumptions, estimation/derivation, limiting distributions,
decision rules, properties, interpretation and pitfalls).
"""

from __future__ import annotations

METHODS: dict[str, dict] = {
    # ------------------------------------------------------------------ #
    "rate_vs_index": {
        "title": "Annual rate vs index level",
        "summary": "The price *index* measures the price level (2015 = 100); the "
        "annual inflation *rate* is its 12-month relative change. The rate is what "
        "is commonly called inflation; the index is the raw series that actually "
        "carries the seasonal pattern.",
        "formulas": [
            r"\pi_t = \frac{I_t - I_{t-12}}{I_{t-12}} \times 100",
            r"\pi_t \approx 100\,\big(\log I_t - \log I_{t-12}\big)",
        ],
        "details": (
            "**Definitions.** Let $I_t$ be the harmonised price index in month $t$. "
            "The year-on-year (YoY) inflation rate is the exact relative change "
            "$\\pi_t = 100\\,(I_t/I_{t-12} - 1)$. The log approximation "
            "$\\pi_t \\approx 100\\,\\Delta_{12}\\log I_t$ is accurate to second order "
            "for small changes and is additive across sub-periods, which is why "
            "log-differences are convenient analytically.\n\n"
            "**Why the YoY rate is (almost) seasonally neutral.** Write the log index "
            "in classical additive form $\\log I_t = \\tau_t + s_t + \\varepsilon_t$ "
            "with a seasonal component satisfying $s_t = s_{t-12}$. Then "
            "$\\Delta_{12}\\log I_t = (\\tau_t-\\tau_{t-12}) + (s_t-s_{t-12}) + "
            "(\\varepsilon_t-\\varepsilon_{t-12})$ and the seasonal term cancels exactly. "
            "Hence the YoY rate removes any *stable* seasonality by construction — its "
            "estimated seasonal strength is ≈ 0. The flip side: YoY is a 12-month moving "
            "operator, so it is **smooth and laggy** — it reacts to a shock only gradually "
            "and keeps reflecting it for a full year (the 'base effect').\n\n"
            "**Consequences for this app.** Study seasonality on the **index level** "
            "(or on month-on-month changes), never on the YoY rate. Conversely, headline "
            "communication and the ECB target are expressed on the YoY rate. Month-on-month "
            "(MoM) growth $100(I_t/I_{t-1}-1)$ is the most timely but the noisiest and is "
            "itself strongly seasonal."
        ),
        "refs": "Eurostat HICP methodology; standard index-number theory.",
    },
    # ------------------------------------------------------------------ #
    "saar": {
        "title": "Seasonally adjusted annualised rate (SAAR)",
        "summary": "Annualises the recent change of a seasonally adjusted index over "
        "a short window (3 or 6 months) to capture momentum far faster than the "
        "12-month rate.",
        "formulas": [
            r"\text{SAAR}^{(k)}_t = \left(\frac{\text{SA}_t}{\text{SA}_{t-k}}\right)^{12/k} - 1",
        ],
        "details": (
            "**Construction.** Start from a seasonally adjusted index $\\text{SA}_t$ "
            "(here from X-13ARIMA-SEATS or STL). Compound the $k$-month growth to an "
            "annual basis with the geometric annualisation exponent $12/k$. For $k=1$ "
            "this is the annualised MoM rate; $k=3$ and $k=6$ trade timeliness for "
            "smoothness.\n\n"
            "**Why annualise geometrically.** If monthly growth were constant at $g$, then "
            "$\\text{SA}_t/\\text{SA}_{t-k} = (1+g)^k$ and the formula returns exactly the "
            "annual rate $(1+g)^{12}-1$. The geometric form is therefore the internally "
            "consistent way to put windows of different length on a common annual scale; an "
            "arithmetic ($\\times 12/k$) annualisation is only a first-order approximation.\n\n"
            "**Interpretation.** SAAR is a *derivative-like* read of underlying inflation: it "
            "turns before the YoY rate. A 3-month SAAR persistently above the YoY rate signals "
            "acceleration of the underlying trend. **Pitfalls:** it inherits all noise and any "
            "revisions of the seasonal adjustment, and short windows ($k=1,3$) can be volatile, "
            "especially for energy. Always read SAAR jointly with the level and the YoY rate."
        ),
        "refs": "Common central-bank momentum measure; BLS/BEA annualisation conventions.",
    },
    # ------------------------------------------------------------------ #
    "contributions": {
        "title": "Contributions to headline inflation",
        "summary": "Decomposes headline inflation into additive contributions from each "
        "sub-component, equal to the component's basket weight times its own rate.",
        "formulas": [
            r"c_{i,t} = w_{i,t}\,\pi_{i,t}",
            r"\pi^{\text{head}}_t \approx \sum_i c_{i,t}",
        ],
        "details": (
            "**Aggregation identity.** The headline index is a weighted average of "
            "component indices, $I^{\\text{head}}_t = \\sum_i w_{i,t} I_{i,t}$ with weights "
            "$w_{i,t}\\ge 0$, $\\sum_i w_{i,t}=1$ (HICP uses a Laspeyres-type chained index "
            "with annually updated weights). Differencing and dividing gives, to first order, "
            "$\\pi^{\\text{head}}_t \\approx \\sum_i w_{i,t}\\,\\pi_{i,t}$, so the contribution "
            "of component $i$ is $c_{i,t} = w_{i,t}\\,\\pi_{i,t}$ in percentage points.\n\n"
            "**Approximations and why the sum is only ≈.** The exact official contributions use "
            "the precise chained-index formula with the previous December's price reference and "
            "the lagged weight $w_{i,t-1}$; the simple product above ignores those chaining and "
            "weight-timing terms, so the column total is close to — but not identical with — the "
            "published headline. In this app the weights are fetched live from the ECB HICP "
            "item-weight series and expressed as fractions of one.\n\n"
            "**Reading it.** A large but narrow contribution (e.g. energy) with a stable core "
            "points to a transitory, mean-reverting shock; broad, positive contributions across "
            "services and non-energy goods indicate entrenched, demand-driven inflation. "
            "Contributions are the natural bridge between the headline print and its drivers."
        ),
        "refs": "Eurostat HICP weights (item-weight series); ECB Economic Bulletin boxes on contributions.",
    },
    # ------------------------------------------------------------------ #
    "adf": {
        "title": "Augmented Dickey-Fuller (ADF) test",
        "summary": "Tests for a unit root (non-stationarity). The null is that the series "
        "has a unit root; rejecting it (small p-value) supports stationarity.",
        "formulas": [
            r"\Delta y_t = \alpha + \beta t + \gamma\, y_{t-1} + \sum_{i=1}^{p}\delta_i\,\Delta y_{t-i} + \varepsilon_t",
            r"H_0:\ \gamma = 0 \quad\text{vs}\quad H_1:\ \gamma < 0",
        ],
        "details": (
            "**Model.** Consider $y_t = \\rho\\, y_{t-1} + \\dots$; a unit root is $\\rho=1$. "
            "Reparameterising with $\\gamma = \\rho-1$ gives the regression above, where the "
            "$p$ lagged differences 'augment' the Dickey-Fuller test to absorb serial "
            "correlation in $\\varepsilon_t$. The deterministic terms (constant $\\alpha$, trend "
            "$\\beta t$) are chosen to match the data; statsmodels selects $p$ by AIC.\n\n"
            "**Hypotheses and statistic.** $H_0:\\gamma=0$ (unit root, difference-nonstationary) "
            "against $H_1:\\gamma<0$ (stationary, mean/trend-reverting). The statistic is the "
            "usual $t$-ratio $\\hat\\gamma/\\operatorname{se}(\\hat\\gamma)$, but **under $H_0$ it "
            "does not converge to a normal**: because $y_{t-1}$ is integrated, the limit is a "
            "functional of a Wiener process $W$, schematically "
            "$\\big(\\int_0^1 W\\,dW\\big)\\big/\\big(\\int_0^1 W^2\\big)^{1/2}$ (the "
            "Dickey-Fuller distribution), which is left-skewed with critical values more "
            "negative than the normal. Hence one must use Dickey-Fuller (MacKinnon) critical "
            "values, reported alongside the statistic.\n\n"
            "**Decision rule.** Reject $H_0$ when the statistic is below the critical value, "
            "equivalently when **p-value < 0.05 ⇒ stationary**. **Caveats:** the ADF test is "
            "known to have low power against persistent-but-stationary (near-unit-root) "
            "alternatives, and it can be distorted by structural breaks or by an MA component "
            "near the unit circle. This motivates pairing it with the KPSS test (complementary "
            "null), which this app does."
        ),
        "refs": "Dickey & Fuller (1979, 1981); Said & Dickey (1984); MacKinnon (1996) critical values.",
    },
    # ------------------------------------------------------------------ #
    "kpss": {
        "title": "KPSS stationarity test",
        "summary": "Tests stationarity with the opposite null to the ADF: here H0 is "
        "(level- or trend-) stationary, so a SMALL p-value signals non-stationarity.",
        "formulas": [
            r"y_t = \beta t + r_t + \varepsilon_t,\qquad r_t = r_{t-1} + u_t,\ \ u_t\sim(0,\sigma_u^2)",
            r"H_0:\ \sigma_u^2 = 0 \quad\text{(stationary)}",
        ],
        "details": (
            "**Components model.** Decompose $y_t$ into a deterministic trend $\\beta t$, a "
            "random walk $r_t$ with innovation variance $\\sigma_u^2$, and a stationary error "
            "$\\varepsilon_t$. The random-walk piece is what makes the series non-stationary, so "
            "the null of stationarity is $H_0:\\sigma_u^2 = 0$ (with $\\beta=0$ this is "
            "level-stationarity; with $\\beta\\neq0$, trend-stationarity).\n\n"
            "**Statistic.** Let $S_t = \\sum_{j=1}^{t} \\hat e_j$ be the partial sums of the "
            "regression residuals and $\\hat\\sigma^2_{\\text{LR}}$ a long-run variance "
            "(Newey-West/Bartlett) estimate. The one-sided LM statistic is "
            "$$\\text{KPSS} = \\frac{1}{n^2\\,\\hat\\sigma^2_{\\text{LR}}}\\sum_{t=1}^{n} S_t^2.$$ "
            "Under $H_0$ it converges to $\\int_0^1 V(r)^2\\,dr$, where $V$ is a (second-level) "
            "Brownian bridge — again a non-standard distribution with tabulated critical values. "
            "Large values reject stationarity.\n\n"
            "**Decision and complementarity.** **p-value ≥ 0.05 ⇒ fail to reject ⇒ stationary.** "
            "Because ADF and KPSS have *opposite* nulls, crossing them is informative and is "
            "exactly what `stationarity_report` does: ADF rejects **and** KPSS does not ⇒ "
            "stationary ($d=0$); ADF fails **and** KPSS rejects ⇒ unit root ($d=1$, difference); "
            "ADF rejects **and** KPSS rejects ⇒ conflicting (often a fractional/near-unit root or "
            "a break); neither rejects ⇒ data uninformative. **Caveat:** results are sensitive to "
            "the long-run-variance bandwidth."
        ),
        "refs": "Kwiatkowski, Phillips, Schmidt & Shin (1992).",
    },
    # ------------------------------------------------------------------ #
    "stl": {
        "title": "STL decomposition",
        "summary": "Seasonal-Trend decomposition using Loess: splits a series additively "
        "into trend, seasonal and remainder components, robustly.",
        "formulas": [
            r"y_t = T_t + S_t + R_t",
        ],
        "details": (
            "**What STL does.** STL estimates the trend $T_t$ and a *slowly time-varying* "
            "seasonal $S_t$ by iterated locally weighted regression (Loess), leaving a remainder "
            "$R_t$. Unlike a fixed seasonal-dummy model it lets the seasonal shape evolve, and it "
            "is non-parametric (no ARIMA model required).\n\n"
            "**Algorithm (inner loop).** Each pass: (1) detrend, $y_t-T_t$; (2) Loess-smooth each "
            "sub-series of like months across years to form a cycle-subseries seasonal; (3) "
            "low-pass filter and subtract to avoid leaking trend into $S_t$; (4) deseasonalise and "
            "Loess-smooth to update $T_t$. The user controls the smoothing spans (seasonal and "
            "trend windows) and the period (here 12).\n\n"
            "**Robustness (outer loop).** With `robust=True` the procedure reweights observations "
            "by their remainder size via Tukey's bisquare, so outliers (e.g. a one-off energy "
            "spike) do not contaminate the trend/seasonal — at the cost of more iterations. "
            "**Interpretation:** $S_t$ reveals the calendar pattern (which months push prices up "
            "or down), $T_t$ the underlying level, and the variance of $R_t$ relative to $S_t$ "
            "drives the seasonal-strength measure. **Caveat:** STL is descriptive (no test, no "
            "forecast distribution) and its outputs depend on the chosen spans."
        ),
        "refs": "Cleveland, Cleveland, McRae & Terpenning (1990), 'STL'.",
    },
    # ------------------------------------------------------------------ #
    "acf_pacf": {
        "title": "Autocorrelation (ACF and PACF)",
        "summary": "The ACF measures correlation of the series with its own lags; the PACF "
        "removes the intervening lags. Spikes at lags 12/24 reveal a yearly cycle and the "
        "shapes suggest ARIMA orders.",
        "formulas": [
            r"\rho_k = \frac{\sum_{t=k+1}^{n}(y_t-\bar y)(y_{t-k}-\bar y)}{\sum_{t=1}^{n}(y_t-\bar y)^2}",
            r"\text{CI}_{95\%}\approx \pm \frac{1.96}{\sqrt{n}}",
        ],
        "details": (
            "**ACF.** $\\rho_k$ estimates $\\operatorname{Corr}(y_t,y_{t-k})$. For white noise "
            "$\\rho_k\\approx 0$ for $k\\ge 1$ and $\\sqrt{n}\\,\\hat\\rho_k \\to \\mathcal N(0,1)$, "
            "giving the $\\pm 1.96/\\sqrt n$ significance bands; spikes outside the bands are "
            "real autocorrelation. Slow geometric decay indicates an AR process or "
            "non-stationarity; a sharp cut-off after lag $q$ indicates an MA($q$).\n\n"
            "**PACF.** The partial autocorrelation $\\phi_{kk}$ is the coefficient on $y_{t-k}$ in "
            "the regression of $y_t$ on $y_{t-1},\\dots,y_{t-k}$ — i.e. the correlation at lag $k$ "
            "after removing the linear effect of the shorter lags (equivalently the last "
            "Yule-Walker coefficient). An AR($p$) has a PACF that cuts off after lag $p$ while its "
            "ACF decays; an MA($q$) has the mirror image. This duality is the classical "
            "Box-Jenkins identification tool.\n\n"
            "**Seasonality and use here.** Significant spikes at $k=12,24$ (and PACF spikes at "
            "$12$) indicate a 12-month seasonal cycle and motivate the seasonal SARIMA orders "
            "$(P,Q)$. **Caveats:** the bands assume stationarity; on a trending or strongly "
            "seasonal series the ACF is dominated by that structure, so differencing first often "
            "makes the plots interpretable."
        ),
        "refs": "Box & Jenkins (1970); Bartlett's formula for the standard errors.",
    },
    # ------------------------------------------------------------------ #
    "seasonal_strength": {
        "title": "Seasonal strength",
        "summary": "A 0-to-1 measure of how much of the non-trend variation is seasonal, "
        "computed from the STL decomposition.",
        "formulas": [
            r"F_S = \max\!\left(0,\; 1 - \frac{\operatorname{Var}(R_t)}{\operatorname{Var}(S_t + R_t)}\right)",
        ],
        "details": (
            "**Definition.** Using the STL components, $F_S$ compares the variance of the "
            "remainder $R_t$ to that of the deseasonalised-detrended part $S_t+R_t$. If the "
            "seasonal component explains most of that variation, $\\operatorname{Var}(R_t)$ is "
            "small relative to $\\operatorname{Var}(S_t+R_t)$ and $F_S\\to 1$; if there is no "
            "seasonal signal, $S_t\\approx 0$ and $F_S\\to 0$. The $\\max(0,\\cdot)$ guards the "
            "small-sample case where the ratio slightly exceeds one.\n\n"
            "**Why this normalisation.** Conditioning on $S_t+R_t$ (rather than total variance) "
            "isolates the seasonal-vs-irregular split *after* the trend is removed, so the measure "
            "is comparable across series with very different trends. An analogous $F_T$ with "
            "$\\operatorname{Var}(T_t+R_t)$ measures trend strength.\n\n"
            "**Reading it here.** On the **index level** inflation series this is typically "
            "moderate-to-high; on the **YoY rate** it is ≈ 0, confirming that the annual rate has "
            "already removed seasonality. As a rule of thumb $F_S \\gtrsim 0.3$-$0.4$ is 'worth "
            "modelling', which the app uses as a heuristic for the seasonal differencing order $D$."
        ),
        "refs": "Wang, Smith & Hyndman (2006); Hyndman & Athanasopoulos, *Forecasting: Principles and Practice*.",
    },
    # ------------------------------------------------------------------ #
    "x13": {
        "title": "X-13ARIMA-SEATS seasonal adjustment",
        "summary": "The reference official seasonal-adjustment method: it fits a regression-"
        "ARIMA model to handle calendar effects and outliers, then extracts the seasonal "
        "component (via SEATS or X-11 filters) to produce a seasonally adjusted series.",
        "formulas": [
            r"y_t = \underbrace{\textstyle\sum_j \beta_j x_{j,t}}_{\text{regressors}} + z_t,\qquad \phi(B)\,\Phi(B^{12})\,(1-B)^d(1-B^{12})^D z_t = \theta(B)\,\Theta(B^{12})\,\varepsilon_t",
            r"y_t = T_t + S_t + I_t \;\Rightarrow\; \text{SA}_t = y_t - S_t",
        ],
        "details": (
            "**Two stages.** (1) *regARIMA*: model the (log) series as deterministic regressors "
            "— trading-day, moving holidays (e.g. Easter), additive/level-shift outliers — plus a "
            "seasonal ARIMA noise $z_t$. This linearises the series, removes calendar effects, and "
            "provides forward/backward forecasts so the seasonal filters do not degrade at the "
            "sample ends. (2) *SEATS* (signal-extraction in an ARIMA framework) or the older *X-11* "
            "moving-average filters then split the linearised series into trend $T_t$, seasonal "
            "$S_t$ and irregular $I_t$; the seasonally adjusted series is $\\text{SA}_t=y_t-S_t$ "
            "(additive) or $y_t/S_t$ (multiplicative).\n\n"
            "**SEATS idea.** Given the fitted ARIMA, SEATS derives the ARIMA models implied for "
            "each unobserved component by a canonical decomposition (assigning as much noise as "
            "possible to the irregular) and applies the corresponding minimum-mean-square-error "
            "(Wiener-Kolmogorov) signal-extraction filter. This is model-based, unlike the "
            "ad-hoc X-11 averages.\n\n"
            "**In this app.** statsmodels merely *wraps* the U.S. Census Bureau `x13as` binary; if "
            "the binary is absent the app **falls back to STL** and labels which method ran. "
            "X-13 is preferred when available because it handles trading-day/holiday effects and "
            "end-point bias far better than STL. **Caveats:** seasonal adjustment is not unique, SA "
            "values get revised as new data arrive, and over-adjustment can distort turning points."
        ),
        "refs": "U.S. Census Bureau X-13ARIMA-SEATS; Gómez & Maravall (SEATS); Findley et al. (1998) on X-12.",
    },
    # ------------------------------------------------------------------ #
    "sarima": {
        "title": "SARIMA model",
        "summary": "Seasonal ARIMA: combines non-seasonal and seasonal autoregressive, "
        "differencing and moving-average terms to model and forecast a monthly series, "
        "with confidence bands.",
        "formulas": [
            r"\phi_p(B)\,\Phi_P(B^{s})\,(1-B)^d(1-B^{s})^D\, y_t = \theta_q(B)\,\Theta_Q(B^{s})\,\varepsilon_t",
            r"\varepsilon_t \sim \mathrm{WN}(0,\sigma^2),\qquad s = 12",
        ],
        "details": (
            "**Backshift form.** With $B y_t = y_{t-1}$, the model SARIMA$(p,d,q)(P,D,Q)_s$ is the "
            "equation above, where $\\phi_p,\\theta_q$ are the non-seasonal AR/MA polynomials of "
            "degree $p,q$; $\\Phi_P,\\Theta_Q$ their seasonal counterparts in $B^s$; and"
            "$(1-B)^d(1-B^s)^D$ applies $d$ regular and $D$ seasonal differences to achieve "
            "stationarity. Expanding the operators shows SARIMA is just an ARMA in the differenced "
            "series with parameter constraints (multiplicative seasonal structure).\n\n"
            "**Conditions.** Causal stationarity requires the roots of $\\phi_p(z)\\Phi_P(z^s)$ to "
            "lie outside the unit circle; invertibility requires the same for "
            "$\\theta_q(z)\\Theta_Q(z^s)$. The app fits with `enforce_stationarity=False`/"
            "`enforce_invertibility=False` to let the optimiser explore freely, then relies on AIC "
            "and residual checks rather than hard constraints.\n\n"
            "**Estimation.** statsmodels writes the model in state-space form and evaluates the "
            "exact Gaussian likelihood via the Kalman filter, maximised by quasi-Newton (the "
            "prediction-error decomposition). Orders are chosen by minimising "
            "$\\text{AIC}=2k-2\\log\\hat L$ ($k$ = number of parameters); the app derives $d,D$ "
            "from the stationarity verdict and seasonal strength and grid-searches $p,q,P,Q$.\n\n"
            "**Forecasting.** Multi-step forecasts come from the Kalman recursion; the $h$-step "
            "forecast variance accumulates the MA($\\infty$) weights, so prediction intervals "
            "**widen with the horizon**. Reported here with a 95% band. **Diagnostics:** the "
            "standardised residuals should be white noise (Ljung-Box) and roughly homoscedastic; "
            "if not, revise the orders. **Caveats:** AIC can overfit on short samples; a seasonal "
            "difference on an already-YoY series can over-difference."
        ),
        "refs": "Box, Jenkins & Reinsel; Durbin & Koopman (state-space & Kalman filter); Hyndman & Athanasopoulos.",
    },
    # ------------------------------------------------------------------ #
    "ljung_box": {
        "title": "Ljung-Box test (residual autocorrelation)",
        "summary": "A portmanteau test of whether the first m residual autocorrelations are "
        "jointly zero — i.e. whether the model residuals look like white noise.",
        "formulas": [
            r"Q(m) = n(n+2)\sum_{k=1}^{m}\frac{\hat\rho_k^2}{\,n-k\,}\;\xrightarrow{d}\;\chi^2_{\,m-r}",
        ],
        "details": (
            "**Statistic.** $\\hat\\rho_k$ are the autocorrelations of the residuals and $n$ the "
            "sample size; the $(n+2)/(n-k)$ weights are a finite-sample improvement over the "
            "original Box-Pierce $n\\sum\\hat\\rho_k^2$. Under $H_0$ (no autocorrelation up to lag "
            "$m$) $Q(m)$ is asymptotically $\\chi^2$ with $m-r$ degrees of freedom, where $r$ is "
            "the number of estimated ARMA parameters (a correction that matters when testing model "
            "residuals rather than raw data).\n\n"
            "**Decision.** Large $Q$ (small p-value) ⇒ reject ⇒ leftover structure the model has "
            "**not** captured. So here the *desirable* outcome is the opposite of most tests: "
            "**p-value ≥ 0.05 ⇒ residuals indistinguishable from white noise ⇒ model adequate.** "
            "The app evaluates it at lags 12 and 24 so that *seasonal* residual correlation is "
            "caught.\n\n"
            "**Caveats.** The test only targets linear autocorrelation — it says nothing about "
            "heteroskedasticity (use an ARCH/McLeod-Li test for that) or non-normality; and the "
            "choice of $m$ matters (too large dilutes power)."
        ),
        "refs": "Ljung & Box (1978); Box & Pierce (1970).",
    },
    # ------------------------------------------------------------------ #
    "ml_features": {
        "title": "Lag features and regularised regression",
        "summary": "Turns the series into a supervised problem — predict y_t from its lags and "
        "calendar dummies — solved with Ridge, Random Forest or Gradient Boosting.",
        "formulas": [
            r"y_t = f\big(y_{t-1},\dots,y_{t-12},\ \Delta y_{t-1},\ \text{month}_t\big) + \varepsilon_t",
            r"\hat\beta_{\text{ridge}} = \arg\min_{\beta}\ \lVert y - X\beta\rVert_2^2 + \alpha\lVert\beta\rVert_2^2 = (X^\top X + \alpha I)^{-1} X^\top y",
        ],
        "details": (
            "**Feature construction.** The series is embedded into a design matrix $X$ whose rows "
            "hold lagged values ($y_{t-1},\\dots$), a short difference, a rolling mean, and "
            "one-hot month indicators (dropping one month as the baseline to avoid collinearity "
            "with the intercept). This 'direct' supervised framing lets any regressor model "
            "non-linear lag dependence that a linear ARIMA cannot.\n\n"
            "**Ridge.** Ordinary least squares is unstable when lag features are collinear "
            "(they are, being shifts of one series). Ridge adds an $\\ell_2$ penalty $\\alpha"
            "\\lVert\\beta\\rVert_2^2$, giving the closed form above; it shrinks coefficients, "
            "trades a little bias for a large variance reduction, and always has a unique solution "
            "since $X^\\top X+\\alpha I\\succ 0$. Equivalently it is the MAP estimate under a "
            "Gaussian prior $\\beta\\sim\\mathcal N(0,\\tau^2 I)$.\n\n"
            "**Tree ensembles.** Random Forest averages decorrelated deep trees (bagging + feature "
            "subsampling) to cut variance; Gradient Boosting fits trees sequentially to the "
            "residual gradient, cutting bias. Both capture interactions and thresholds (e.g. "
            "regime-like behaviour) but cannot extrapolate beyond the range seen in training — a "
            "real limitation for a trending index, which is why the app forecasts the (more "
            "stationary) rate and uses differences/lags.\n\n"
            "**Pitfalls.** Feature importances are descriptive, not causal; with ~140 monthly "
            "points these models are *baselines*, and honest evaluation requires the walk-forward "
            "backtest rather than in-sample fit."
        ),
        "refs": "Hoerl & Kennard (1970); Breiman (2001, Random Forests); Friedman (2001, Gradient Boosting); Hastie, Tibshirani & Friedman, *ESL*.",
    },
    # ------------------------------------------------------------------ #
    "backtest": {
        "title": "Walk-forward (rolling-origin) backtest",
        "summary": "Evaluates a model the way it would actually be used: train only on the past, "
        "predict the next month, roll forward. The resulting error estimates true forecast error.",
        "formulas": [
            r"\hat y_t = f_{\hat\theta(\,\cdot\le t-1)}\big(\mathcal F_{t-1}\big),\qquad t = n-h+1,\dots,n",
        ],
        "details": (
            "**Why not a random split.** Time series violate the i.i.d. assumption behind "
            "ordinary cross-validation: shuffling leaks the future into the training set. "
            "Rolling-origin evaluation respects the arrow of time — at each origin $t$ the model is "
            "(re)fit on $\\mathcal F_{t-1}=\\{y_1,\\dots,y_{t-1}\\}$ and used to predict $y_t$.\n\n"
            "**Expanding vs sliding window.** The app uses an *expanding* window (training set "
            "grows) over the last $h$ months. For ML models it refits the supervised estimator at "
            "each step; for SARIMA it fits once and extends the state with each realised "
            "observation (Kalman `append` without re-estimating parameters) — the standard "
            "efficient one-step-ahead scheme, so ML and SARIMA are scored identically.\n\n"
            "**What it buys.** Because the feature pipeline is the same in backtest and in the live "
            "forecast, the backtest MAE/RMSE are honest estimates of out-of-sample error and the "
            "residual standard deviation seeds the prediction intervals. **Caveats:** a single "
            "$h$-month window is itself a noisy estimate of skill; results depend on the window, "
            "and very short training sets early in an expanding scheme can be unstable."
        ),
        "refs": "Tashman (2000); Hyndman & Athanasopoulos (time-series cross-validation).",
    },
    # ------------------------------------------------------------------ #
    "metrics": {
        "title": "Error metrics (MAE, RMSE, MASE, sMAPE)",
        "summary": "Four complementary accuracy measures: average error (MAE), large-error-"
        "sensitive (RMSE), error relative to a naive benchmark (MASE), and percentage error (sMAPE).",
        "formulas": [
            r"\text{MAE} = \tfrac{1}{n}\sum_t |y_t-\hat y_t|,\qquad \text{RMSE} = \sqrt{\tfrac{1}{n}\sum_t (y_t-\hat y_t)^2}",
            r"\text{MASE} = \frac{\text{MAE}}{\frac{1}{n-m}\sum_{t>m} |y_t - y_{t-m}|},\qquad \text{sMAPE} = \frac{100}{n}\sum_t \frac{2\,|\hat y_t - y_t|}{|\hat y_t| + |y_t|}",
        ],
        "details": (
            "**MAE vs RMSE.** Both are in the units of the series (here percentage points). MAE is "
            "the mean absolute error and is minimised by the conditional *median*; RMSE penalises "
            "large misses quadratically and is minimised by the conditional *mean*, so RMSE ≥ MAE "
            "always, with a gap that grows with error dispersion. Use RMSE when big errors are "
            "disproportionately costly.\n\n"
            "**MASE.** Scale-free: it divides the MAE by the in-sample MAE of the **seasonal-naive** "
            "forecast ($\\hat y_t = y_{t-m}$, $m=12$). Thus **MASE < 1 means the model beats the "
            "seasonal-naive benchmark** and MASE > 1 means it loses to it — the key robustness "
            "check, and the metric the bake-off ranks on. It is well defined whenever the series is "
            "not constant and is comparable across series of different scales.\n\n"
            "**sMAPE.** A symmetric percentage error in $[0,200]\\%$; symmetric because the "
            "denominator averages $|\\hat y|$ and $|y|$ rather than using $|y|$ alone. **Caveats:** "
            "any percentage error is unstable when values are near zero (a real issue for an "
            "inflation rate crossing 0), and sMAPE is still not perfectly symmetric; MASE is the "
            "more reliable headline here."
        ),
        "refs": "Hyndman & Koehler (2006); Makridakis (1993, sMAPE).",
    },
    # ------------------------------------------------------------------ #
    "zc_inflation_swap": {
        "title": "Zero-coupon inflation swap pricing",
        "summary": "A zero-coupon inflation swap (ZCIS) exchanges, at maturity only, the "
        "realised index ratio against a compounded fixed rate. The market quotes the fair "
        "fixed rate (the breakeven b(T)); an existing swap is marked to market by discounting "
        "the difference between the projected and contractual index ratios.",
        "formulas": [
            r"\text{float leg}(T) = N\left(\frac{I(T)}{I(t_0)} - 1\right),\qquad \text{fixed leg}(T) = N\big((1+K)^T - 1\big)",
            r"\frac{\mathbb{E}^{\mathbb{Q}_T}[I(T)]}{I(t_0)} = (1+b(T))^{T}",
            r"\text{NPV}_{\text{rec. infl.}} = N\,P(0,T)\big[(1+b(T))^{T} - (1+K)^{T}\big]",
        ],
        "details": (
            "**Instrument.** A ZCIS has a single exchange at maturity $T$ (in years). The "
            "inflation receiver gets the index growth $I(T)/I(t_0)-1$ and pays the compounded "
            "fixed rate $(1+K)^T-1$; netting the common $-1$, the settlement is "
            "$N\\big(I(T)/I(t_0)-(1+K)^T\\big)$. $I$ is the reference HICP (for EUR, HICP "
            "ex-tobacco), typically with a 2-3 month publication lag handled by the standard "
            "interpolation of the reference index — a detail abstracted away here.\n\n"
            "**Breakeven and projected index.** Under the $T$-forward measure $\\mathbb Q_T$ the "
            "fair fixed rate solves $\\mathbb E^{\\mathbb Q_T}[I(T)]/I(t_0) = (1+b(T))^T$; hence "
            "the quoted ZC rate $b(T)$ *is* the risk-neutral annualised expected inflation to $T$, "
            "and the **projected index** is $I(t_0)(1+b(T))^T$. The 1-period forward inflation is "
            "read off the curve as $f(T_1,T_2)=\\big[(1+b(T_2))^{T_2}/(1+b(T_1))^{T_1}\\big]^{1/(T_2-T_1)}-1$, "
            "the analogue of forward rates from discount factors.\n\n"
            "**Mark-to-market.** For a seasoned swap with contractual rate $K$, only the fixed "
            "leg is known and the floating leg's risk-neutral expectation is $(1+b(T))^T-1$, so "
            "the value to the inflation receiver is $N\\,P(0,T)\\big[(1+b(T))^T-(1+K)^T\\big]$ "
            "with $P(0,T)$ the nominal discount factor (here $(1+r)^{-T}$). The fair-value "
            "condition $K=b(T)$ gives zero NPV at inception. The inflation **PV01** "
            "$\\partial\\text{NPV}/\\partial b \\approx N\\,P(0,T)\\,T(1+b)^{T-1}\\times 10^{-4}$ "
            "is the P&L for a 1bp move in the breakeven.\n\n"
            "**Curve construction.** Quotes exist only at standard tenors (1-30y). Interpolating "
            "the *rate* linearly is not arbitrage-free; instead interpolate the **cumulative index "
            "ratio** $R(T)=(1+b(T))^T$ log-linearly (equivalently linearly in $T\\log(1+b)$) and "
            "recover $b(T)=R(T)^{1/T}-1$. This keeps the projected index monotone and consistent "
            "across maturities. **Caveats omitted in this simplified pricer:** seasonality of the "
            "monthly index, the indexation lag and base-month interpolation, the convexity "
            "adjustment from the inflation/nominal-rate correlation, and bid/offer."
        ),
        "refs": "Brigo & Mercurio, *Interest Rate Models* (inflation chapter); Kerkhof, 'Inflation Derivatives Explained' (Lehman, 2005); Deacon, Derry & Mirfendereski, *Inflation-Indexed Securities*.",
    },
    # ------------------------------------------------------------------ #
    "prediction_intervals": {
        "title": "Prediction intervals",
        "summary": "Quantify forecast uncertainty as a band around the point forecast. For the ML "
        "models the band is built from the walk-forward residual spread; SARIMA gives an exact "
        "model-based interval.",
        "formulas": [
            r"\hat y_{t+h} \pm z_{0.975}\,\hat\sigma\,\sqrt{h},\qquad z_{0.975}\approx 1.96",
        ],
        "details": (
            "**Idea.** A point forecast without an interval is not actionable. A "
            "$(1-\\alpha)$ prediction interval should contain the realised value with probability "
            "$1-\\alpha$. The width is driven by the forecast-error variance, which grows with the "
            "horizon $h$.\n\n"
            "**ML approximation used here.** Let $\\hat\\sigma$ be the standard deviation of the "
            "one-step walk-forward residuals. Assuming those errors are zero-mean, roughly "
            "homoscedastic and accumulate like a random walk, the $h$-step error variance scales "
            "as $h\\hat\\sigma^2$, giving the $\\pm 1.96\\,\\hat\\sigma\\sqrt h$ band above. This is "
            "deliberately simple and **approximate**: it ignores parameter-estimation uncertainty, "
            "any heteroskedasticity or fat tails, and the error-compounding specific to recursive "
            "multi-step forecasts.\n\n"
            "**SARIMA contrast.** For SARIMA the interval is exact under the model: the Kalman "
            "filter returns the $h$-step forecast variance from the MA($\\infty$) representation, "
            "$\\operatorname{Var}(e_{t+h}) = \\sigma^2\\sum_{j=0}^{h-1}\\psi_j^2$, and the interval "
            "is $\\hat y_{t+h}\\pm z_{0.975}\\sqrt{\\operatorname{Var}(e_{t+h})}$. **Reading it:** "
            "treat the ML band as indicative and the SARIMA band as model-based; both widen with "
            "horizon, reflecting genuinely growing uncertainty."
        ),
        "refs": "Hyndman & Athanasopoulos (prediction intervals); Brockwell & Davis (ARMA forecast variance).",
    },
}

# Display order in the Guide -> Methodology section.
ALL_KEYS = [
    "rate_vs_index", "saar", "contributions", "adf", "kpss", "stl", "acf_pacf",
    "seasonal_strength", "x13", "sarima", "ljung_box", "ml_features", "backtest",
    "metrics", "prediction_intervals", "zc_inflation_swap",
]


def method(key: str) -> dict:
    """Return the methodology content for one method (empty dict if unknown)."""
    return METHODS.get(key, {})
