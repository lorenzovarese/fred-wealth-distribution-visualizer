"""Download the Distributional Financial Accounts directly from the Federal Reserve.

No API key is required: the Board publishes a zip with CSV files at
https://www.federalreserve.gov/releases/z1/dataviz/dfa/
"""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from .groups import GROUPS

DFA_ZIP_URL = "https://www.federalreserve.gov/releases/z1/dataviz/download/zips/dfa.zip"
SHARES_CSV = "dfa-networth-shares.csv"
LEVELS_CSV = "dfa-networth-levels.csv"
LEVELS_DETAIL_CSV = "dfa-networth-levels-detail.csv"
CPI_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL"
DEFAULT_CPI_CACHE = Path.home() / ".cache" / "wealthviz" / "cpi.csv"
DEFAULT_CACHE = Path.home() / ".cache" / "wealthviz" / "dfa.zip"


def _download(url: str, timeout: float) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "wealthviz"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _write_atomic(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(payload)
    tmp.replace(path)


def download_dfa(cache: Path = DEFAULT_CACHE, refresh: bool = False, timeout: float = 60) -> Path:
    """Download the DFA zip into ``cache`` (unless already there) and return its path."""
    cache = Path(cache)
    if cache.exists() and not refresh:
        return cache
    payload = _download(DFA_ZIP_URL, timeout)
    zipfile.ZipFile(io.BytesIO(payload)).testzip()  # fail early on a broken download
    _write_atomic(cache, payload)
    return cache


# Asset items that add up to total "Assets" in the DFA tables.
ASSET_COMPONENTS = [
    "Real estate",
    "Consumer durables",
    "Corporate equities and mutual fund shares",
    "DB pension entitlements",
    "DC pension entitlements",
    "Unincorporated businesses",
    "Other assets",
]


def _read_table(source: str | Path, member: str) -> pd.DataFrame:
    source = Path(source)
    if source.suffix == ".zip":
        with zipfile.ZipFile(source) as zf:
            with zf.open(member) as fh:
                df = pd.read_csv(fh)
    else:
        df = pd.read_csv(source)
    unknown = set(df["Category"]) - set(GROUPS)
    if unknown:
        raise ValueError(f"Unexpected wealth groups in DFA data: {sorted(unknown)}")
    return df


def read_dfa_shares(source: str | Path) -> pd.DataFrame:
    """Read the net-worth-percentile shares table from a DFA zip or extracted CSV.

    Returns a long DataFrame with columns ``Date``, ``Category`` and one column per
    asset/liability item (values in percent of the U.S. total).
    """
    return _read_table(source, SHARES_CSV)


def read_dfa_levels(source: str | Path) -> pd.DataFrame:
    """Read the net-worth-percentile levels table (millions of U.S. dollars)."""
    return _read_table(source, LEVELS_CSV)


def read_dfa_levels_detail(source: str | Path) -> pd.DataFrame:
    """Read the detailed levels table, which also carries ``Household count``."""
    return _read_table(source, LEVELS_DETAIL_CSV)


def _quarter_index(dates: pd.Index) -> pd.DatetimeIndex:
    return pd.PeriodIndex(pd.Index(dates).str.replace(":", ""), freq="Q").to_timestamp()


def net_worth_per_household(detail: pd.DataFrame) -> pd.DataFrame:
    """Average net worth per household (U.S. dollars, nominal) for each group and quarter.

    Indexed by quarter start date, one column per group in :data:`GROUPS`.
    Note: these are *group averages*; households move in and out of a group over time.
    """
    df = detail.assign(nwph=detail["Net worth"] * 1e6 / detail["Household count"])
    wide = df.pivot(index="Date", columns="Category", values="nwph")[GROUPS]
    wide.index = _quarter_index(wide.index)
    wide.columns.name = None
    return wide.sort_index()


def read_cpi(source: str | Path) -> pd.Series:
    """Read a FRED CPIAUCSL CSV and return the quarterly average, indexed by quarter start.

    Quarters with fewer than two monthly observations are dropped (FRED has gaps, e.g.
    no October 2025 reading, so requiring all three would lose whole quarters).
    """
    cpi = pd.read_csv(source, parse_dates=["observation_date"], index_col="observation_date")
    monthly = pd.to_numeric(cpi.iloc[:, 0], errors="coerce").dropna()
    grouped = monthly.groupby(monthly.index.to_period("Q"))
    quarterly = grouped.mean()[grouped.count() >= 2]
    quarterly.index = quarterly.index.to_timestamp()
    quarterly.name = "CPI"
    return quarterly


def load_cpi(cache: Path = DEFAULT_CPI_CACHE, refresh: bool = False, timeout: float = 60) -> pd.Series:
    """Download (or reuse) CPI-U from FRED (no API key) and return quarterly averages."""
    cache = Path(cache)
    if refresh or not cache.exists():
        _write_atomic(cache, _download(CPI_URL, timeout))
    return read_cpi(cache)


def deflate(nominal: pd.DataFrame, cpi: pd.Series) -> pd.DataFrame:
    """Convert nominal dollars to dollars of the last quarter in ``nominal``."""
    missing = nominal.index.difference(cpi.index)
    if len(missing):
        raise ValueError(f"CPI missing for {len(missing)} quarter(s), e.g. {missing[0]:%Y-%m}")
    factors = cpi.loc[nominal.index]
    return nominal.mul(factors.iloc[-1] / factors, axis=0)


def annualized_growth(real: pd.DataFrame) -> pd.Series:
    """Compound annual growth rate (%) from the first to the last quarter."""
    years = (real.index[-1] - real.index[0]).days / 365.25
    return ((real.iloc[-1] / real.iloc[0]) ** (1 / years) - 1) * 100


def average_share(levels: pd.DataFrame, item: str) -> pd.Series:
    """Average over all quarters of ``item`` as a percent of each group's assets."""
    ratio = levels[item] / levels["Assets"] * 100
    return ratio.groupby(levels["Category"]).mean()[GROUPS]


def composition_history(levels: pd.DataFrame) -> pd.DataFrame:
    """Composition of each group's assets in every quarter.

    Returns a DataFrame indexed by quarter start date whose columns are a
    MultiIndex ``(item, group)`` for each item in :data:`ASSET_COMPONENTS`,
    values in percent of that group's total assets.
    """
    ratio = levels[ASSET_COMPONENTS].div(levels["Assets"], axis=0) * 100
    ratio[["Date", "Category"]] = levels[["Date", "Category"]]
    wide = ratio.pivot(index="Date", columns="Category", values=ASSET_COMPONENTS)
    wide = wide.reindex(columns=pd.MultiIndex.from_product([ASSET_COMPONENTS, GROUPS]))
    wide.index = _quarter_index(wide.index)
    return wide.sort_index()


def composition_for_quarter(
    levels: pd.DataFrame, quarter: str | None = None
) -> tuple[pd.DataFrame, pd.Series, str]:
    """Composition of each group's own assets for one quarter.

    Returns ``(composition, debt_ratio, period)``: ``composition`` is indexed by
    group (richest first) with one column per item in :data:`ASSET_COMPONENTS`,
    in percent of that group's total assets; ``debt_ratio`` is each group's
    liabilities as a percent of its assets.
    """
    available = quarters(levels)
    quarter = quarter or available[-1]
    if quarter not in available:
        raise ValueError(f"Quarter {quarter!r} not in data ({available[0]} … {available[-1]})")
    snap = levels[levels["Date"] == quarter].set_index("Category").drop(columns="Date").loc[GROUPS].astype(float)
    composition = snap[ASSET_COMPONENTS].div(snap["Assets"], axis=0) * 100
    debt_ratio = snap["Liabilities"] / snap["Assets"] * 100
    composition.index.name = debt_ratio.index.name = None
    year, q = quarter.split(":")
    return composition, debt_ratio, f"{q} {year}"


def quarters(df: pd.DataFrame) -> list[str]:
    """Return the available quarters (``"YYYY:Qn"``) in chronological order."""
    return sorted(df["Date"].unique(), key=_quarter_key)


def _quarter_key(q: str) -> tuple[int, int]:
    year, quarter = q.split(":Q")
    return int(year), int(quarter)


def shares_for_quarter(df: pd.DataFrame, quarter: str | None = None) -> tuple[pd.DataFrame, str]:
    """Pivot one quarter into the same shape returned by :func:`parse_fred_text`.

    ``quarter`` defaults to the latest one available.
    """
    available = quarters(df)
    quarter = quarter or available[-1]
    if quarter not in available:
        raise ValueError(f"Quarter {quarter!r} not in data ({available[0]} … {available[-1]})")
    snap = df[df["Date"] == quarter].set_index("Category").drop(columns="Date")
    shares = snap.T[GROUPS]
    shares.index.name = "category"
    shares.columns.name = None
    year, q = quarter.split(":")
    return shares.astype(float), f"{q} {year}"


def load_dfa_shares(
    quarter: str | None = None, cache: Path = DEFAULT_CACHE, refresh: bool = False
) -> tuple[pd.DataFrame, str, pd.DataFrame]:
    """Download (or reuse) the DFA zip; return ``(shares, period, full_history)``."""
    df = read_dfa_shares(download_dfa(cache, refresh=refresh))
    shares, period = shares_for_quarter(df, quarter)
    return shares, period, df


def load_dfa_levels(cache: Path = DEFAULT_CACHE, refresh: bool = False) -> pd.DataFrame:
    """Download (or reuse) the DFA zip and return the levels table."""
    return read_dfa_levels(download_dfa(cache, refresh=refresh))


def load_dfa_levels_detail(cache: Path = DEFAULT_CACHE, refresh: bool = False) -> pd.DataFrame:
    """Download (or reuse) the DFA zip and return the detailed levels table."""
    return read_dfa_levels_detail(download_dfa(cache, refresh=refresh))
