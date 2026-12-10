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
DEFAULT_CACHE = Path.home() / ".cache" / "wealthviz" / "dfa.zip"


def download_dfa(cache: Path = DEFAULT_CACHE, refresh: bool = False, timeout: float = 60) -> Path:
    """Download the DFA zip into ``cache`` (unless already there) and return its path."""
    cache = Path(cache)
    if cache.exists() and not refresh:
        return cache
    cache.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(DFA_ZIP_URL, headers={"User-Agent": "wealthviz"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = response.read()
    zipfile.ZipFile(io.BytesIO(payload)).testzip()  # fail early on a broken download
    tmp = cache.with_suffix(".tmp")
    tmp.write_bytes(payload)
    tmp.replace(cache)
    return cache


def read_dfa_shares(source: str | Path) -> pd.DataFrame:
    """Read the net-worth-percentile shares table from a DFA zip or extracted CSV.

    Returns a long DataFrame with columns ``Date``, ``Category`` and one column per
    asset/liability item (values in percent of the U.S. total).
    """
    source = Path(source)
    if source.suffix == ".zip":
        with zipfile.ZipFile(source) as zf:
            with zf.open(SHARES_CSV) as fh:
                df = pd.read_csv(fh)
    else:
        df = pd.read_csv(source)
    unknown = set(df["Category"]) - set(GROUPS)
    if unknown:
        raise ValueError(f"Unexpected wealth groups in DFA data: {sorted(unknown)}")
    return df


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
