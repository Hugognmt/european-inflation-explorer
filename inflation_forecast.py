"""Headless CLI for inflation forecasting (no UI).

Fetches a single ICP series straight from the ECB, runs a model, and prints a
backtest + forecast. Like both apps, it talks to the core through
``inflation.service`` only. Useful for scripting / cron / quick sanity checks.

Examples
--------
    python inflation_forecast.py                       # euro-area headline, Ridge
    python inflation_forecast.py --area DE --item XEF000 --model "Random Forest"
    python inflation_forecast.py --list                # show available codes
"""

from __future__ import annotations

import argparse
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from inflation import service as svc


def _print_catalog() -> None:
    print("Reference areas:")
    for k, v in svc.reference_areas().items():
        print(f"  {k:6s} {v}")
    print("\nComponents (ICP_ITEM):")
    for k, v in svc.components().items():
        print(f"  {k:8s} {v}")
    print("\nModels:")
    for name in svc.forecast_models():
        print(f"  - {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="ECB HICP forecasting CLI")
    parser.add_argument("--area", default="U2", help="REF_AREA code (default U2)")
    parser.add_argument("--item", default=svc.HEADLINE_ITEM, help="ICP_ITEM code")
    parser.add_argument("--model", default="Ridge regression", choices=svc.forecast_models())
    parser.add_argument("--horizon", type=int, default=12, help="months ahead")
    parser.add_argument("--test", type=int, default=12, help="backtest window (months)")
    parser.add_argument("--start", default=svc.default_start(), help="start period")
    parser.add_argument("--list", action="store_true", help="list codes and exit")
    args = parser.parse_args()

    if args.list:
        _print_catalog()
        return

    label = f"{svc.area_name(args.area)} · {svc.item_name(args.item)}"
    print(f"Fetching {label} (annual rate) from ECB...")
    df = svc.fetch_series_raw(args.area, args.item, svc.RATE, start=args.start)
    if df.empty:
        print("No data returned for that series key.")
        return

    series = df.set_index("date")["value"]
    print(f"  {len(series)} obs, {series.index.min():%Y-%m} to {series.index.max():%Y-%m}, "
          f"latest {series.iloc[-1]:.2f}%\n")

    result = svc.run_forecast(series, args.model, horizon=args.horizon, test_size=args.test)
    if "error" in result.metrics:
        print("Could not forecast:", result.metrics["error"])
        return

    print(f"Model: {result.model_name}")
    print(f"Backtest ({args.test}m): MAE {result.metrics['MAE']:.2f}pp, "
          f"RMSE {result.metrics['RMSE']:.2f}pp\n")
    print(f"Forecast (next {args.horizon} months):")
    for ts, val in result.forecast.items():
        print(f"  {ts:%Y-%m}  {val:6.2f}%")


if __name__ == "__main__":
    main()
