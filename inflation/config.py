"""Central catalog and constants for ECB ICP / HICP series.

Everything that describes *what* data exists lives here so the API client, the
data layer and the UI all speak the same language.

ICP series-key dimensions:
    FREQ . REF_AREA . ADJUSTMENT . ICP_ITEM . STO . ICP_SUFFIX
e.g. ICP.M.U2.N.000000.4.ANR
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

# --------------------------------------------------------------------------- #
# ECB API
# --------------------------------------------------------------------------- #
BASE_URL = "https://data-api.ecb.europa.eu/service/data"
FLOW = "ICP"
ADJUSTMENT = "N"  # neither seasonally nor working-day adjusted
STO = "4"  # index-related observation
ECB_TARGET = 2.0  # ECB medium-term inflation target (%)

# --------------------------------------------------------------------------- #
# Dimensions
# --------------------------------------------------------------------------- #
# REF_AREA
REF_AREAS: dict[str, str] = {
    "U2": "Euro area",
    "DE": "Germany",
    "FR": "France",
    "IT": "Italy",
    "ES": "Spain",
    "NL": "Netherlands",
    "BE": "Belgium",
    "GR": "Greece",
    "PT": "Portugal",
    "IE": "Ireland",
    "AT": "Austria",
    "FI": "Finland",
}

# ICP_ITEM — the breakdowns inflation traders watch.
ITEMS: dict[str, str] = {
    "000000": "Headline (all-items HICP)",
    "XEF000": "Core (ex energy & food)",
    "NRGY00": "Energy",
    "FOOD00": "Food incl. alcohol & tobacco",
    "IGXE00": "Non-energy industrial goods",
    "SERV00": "Services",
}

# The four "core" sub-aggregates that decompose headline inflation
# (energy + food + NEIG + services ≈ all-items).
DECOMPOSITION_ITEMS = ["NRGY00", "FOOD00", "IGXE00", "SERV00"]
HEADLINE_ITEM = "000000"
CORE_ITEM = "XEF000"

# Full HICP breakdown by COICOP division (codes 010000..120000). These 12
# components are mutually exclusive and their weights sum to 1000 per mille —
# the exhaustive component decomposition behind the ECAN-style breakdown.
COICOP_ITEMS: dict[str, str] = {
    "010000": "Food & non-alcoholic beverages",
    "020000": "Alcoholic beverages & tobacco",
    "030000": "Clothing & footwear",
    "040000": "Housing, water, electricity, gas & other fuels",
    "050000": "Furnishings & household equipment",
    "060000": "Health",
    "070000": "Transport",
    "080000": "Communications",
    "090000": "Recreation & culture",
    "100000": "Education",
    "110000": "Restaurants & hotels",
    "120000": "Miscellaneous goods & services",
}

# Alternative "economic" decomposition (also sums to ~1000 per mille).
ECONOMIC_ITEMS = ["NRGY00", "FOOD00", "IGXE00", "SERV00"]

# Every HICP item the data loader can retrieve (headline + core + both
# decomposition schemes + goods aggregate + COICOP divisions), de-duplicated.
ALL_HICP_ITEMS = list(dict.fromkeys(
    [HEADLINE_ITEM, CORE_ITEM, *ECONOMIC_ITEMS, "GOODS0", *COICOP_ITEMS]
))

# Names for every code we know about (used by item_name / labels everywhere).
ITEM_NAMES: dict[str, str] = {**ITEMS, **COICOP_ITEMS, "GOODS0": "Goods"}

# ICP_SUFFIX
SUFFIXES: dict[str, str] = {
    "ANR": "Annual rate of change (%)",
    "INX": "Index level (2015 = 100)",
}
RATE_SUFFIX = "ANR"
INDEX_SUFFIX = "INX"
WEIGHT_SUFFIX = "INW"  # item weight (per mille of the basket)


def default_start() -> str:
    """A sensible default history start (year only, 12 years back)."""
    return str(date.today().year - 12)


def area_name(code: str) -> str:
    return REF_AREAS.get(code, code)


def item_name(code: str) -> str:
    return ITEM_NAMES.get(code, code)


def suffix_name(code: str) -> str:
    return SUFFIXES.get(code, code)


def pretty_label(ref_area: str, item: str) -> str:
    """Human label used across charts/tables, e.g. 'Euro area · Core'."""
    return f"{area_name(ref_area)} · {item_name(item)}"
