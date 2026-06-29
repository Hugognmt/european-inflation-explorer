"""Bloomberg market-data input.

A thin client over **xbbg** (which itself wraps the official ``blpapi`` SDK and
needs a running Bloomberg terminal / B-PIPE). It is written so the rest of the
app can *prepare* for live data without requiring Bloomberg to be installed:
when xbbg or a terminal is unavailable, ``BloombergClient.available`` is False
and the data methods raise :class:`BloombergUnavailable` with a clear message,
which callers catch to fall back to a manual or replicated curve.

Typical use (with a terminal):

    bbg = BloombergClient()
    if bbg.available:
        curve = bbg.zc_inflation_curve()          # latest EUR ZC inflation swaps
        hist  = bbg.historical(["EUSWI10 Curncy"], start="2020-01-01")

Reference: EUR zero-coupon inflation swap rates (HICP ex-tobacco) are quoted on
Bloomberg as ``EUSWI{tenor} Curncy`` (e.g. ``EUSWI10 Curncy`` = 10-year).
"""

from __future__ import annotations

import logging
from datetime import date

import pandas as pd

logger = logging.getLogger(__name__)


class BloombergUnavailable(RuntimeError):
    """Raised when a Bloomberg data call is attempted without a working backend."""


class BloombergClient:
    """Wrapper around ``xbbg.blp`` for inflation-swap and related market data."""

    #: EUR ZC inflation swap tickers (HICP ex-tobacco) by tenor in years.
    EUR_ZC_INFLATION_TICKERS: dict[int, str] = {
        t: f"EUSWI{t} Curncy"
        for t in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 25, 30)
    }

    def __init__(self) -> None:
        self._blp = self._load_backend()

    # -- backend management ------------------------------------------------ #
    @staticmethod
    def _load_backend():
        """Import ``xbbg.blp`` lazily; return None if unavailable."""
        try:
            from xbbg import blp  # noqa: PLC0415  (optional dependency)
            return blp
        except Exception as exc:  # ImportError, or blpapi/terminal not present
            logger.info("Bloomberg backend unavailable: %s", exc)
            return None

    @property
    def available(self) -> bool:
        return self._blp is not None

    def _require(self) -> None:
        if self._blp is None:
            raise BloombergUnavailable(
                "Bloomberg is not available: install `xbbg` (and `blpapi`) and run "
                "this app on a machine with a Bloomberg terminal / B-PIPE session."
            )

    # -- generic data calls ------------------------------------------------ #
    def historical(
        self,
        tickers: str | list[str],
        fields: str | list[str] = "PX_LAST",
        start: str | date | None = None,
        end: str | date | None = None,
    ) -> pd.DataFrame:
        """Historical data (``bdh``). Returns a tidy/wide DataFrame from xbbg."""
        self._require()
        if start is None:
            start = f"{date.today().year - 12}-01-01"
        return self._blp.bdh(tickers=tickers, flds=fields, start_date=str(start),
                             end_date=str(end) if end else "")

    def reference(self, tickers: str | list[str], fields: str | list[str]) -> pd.DataFrame:
        """Point-in-time reference data (``bdp``)."""
        self._require()
        return self._blp.bdp(tickers=tickers, flds=fields)

    # -- inflation-swap helpers ------------------------------------------- #
    def zc_inflation_curve(self, tenors: list[int] | None = None) -> pd.Series:
        """Latest EUR ZC inflation swap curve as a Series (index = tenor years,
        value = rate in percent)."""
        self._require()
        tenors = tenors or sorted(self.EUR_ZC_INFLATION_TICKERS)
        tickers = [self.EUR_ZC_INFLATION_TICKERS[t] for t in tenors]
        ref = self.reference(tickers, "PX_LAST")
        # xbbg returns a DataFrame indexed by ticker with a 'px_last' column.
        out = {}
        for t, tk in zip(tenors, tickers):
            try:
                out[t] = float(ref.loc[tk].iloc[0])
            except Exception:
                continue
        return pd.Series(out).sort_index()

    def zc_inflation_history(
        self, tenor: int = 10, start: str | date | None = None
    ) -> pd.Series:
        """History of one EUR ZC inflation swap tenor (percent)."""
        self._require()
        ticker = self.EUR_ZC_INFLATION_TICKERS[tenor]
        df = self.historical(ticker, "PX_LAST", start=start)
        return df.iloc[:, 0] if not df.empty else pd.Series(dtype=float)
