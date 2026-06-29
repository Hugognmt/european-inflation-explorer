"""Core package for the European inflation explorer.

Front-ends should import :mod:`inflation.service` only — it is the public
facade over everything below and carries no UI dependencies.

Submodules
----------
service       Public facade used by the UI / CLI.
config        Series catalog (areas, components, measures) and constants.
ecb_client    Thin client for the ECB Data Portal (SDMX) REST API.
data_loader   On-disk CSV persistence + tidy / wide panel builders.
analysis      Analytical functions: economist, statistician, data_scientist.
models        Forecasting model registry + backtesting.
"""

from . import config, data_loader, ecb_client, service  # noqa: F401

__all__ = ["service", "config", "ecb_client", "data_loader", "analysis", "models"]
