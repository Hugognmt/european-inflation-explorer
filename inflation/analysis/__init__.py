"""Analytical modules — pure functions, no UI dependencies.

* :mod:`economist`      — decomposition, contributions, core-vs-headline narrative.
* :mod:`statistician`   — stationarity, STL, autocorrelation, correlation, volatility.
* :mod:`seasonality`    — seasonal pattern/strength, X-13ARIMA-SEATS, SARIMA.
* :mod:`data_scientist` — feature engineering and ML forecasting glue.
"""

from . import data_scientist, ecan, economist, quant, seasonality, statistician  # noqa: F401

__all__ = ["economist", "statistician", "seasonality", "data_scientist", "quant", "ecan"]
