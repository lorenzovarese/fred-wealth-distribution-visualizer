"""Parse tables copied (Ctrl+A / Ctrl+C) from the FRED release-tables web page.

The expected layout is a category header such as ``Share of Total Assets``
followed by rows like::

    Held by the Top 0.1% (99.9th to 100th Wealth Percentiles)  Q4 2024  12.4  12.4  12.1

Each row carries a period label and up to three values (latest, previous quarter,
year ago). The overlapping "Top 1%" aggregate is skipped because it equals
Top 0.1% + 99th–99.9th.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from .groups import GROUPS

# Order matters: more specific patterns first.
_GROUP_PATTERNS = [
    ("TopPt1", re.compile(r"top\s*0\.1\s*%", re.I)),
    ("RemainingTop1", re.compile(r"99th\s+to\s+99\.9th", re.I)),
    ("Top1", re.compile(r"top\s*1\s*%", re.I)),  # overlapping aggregate, ignored
    ("Next9", re.compile(r"90th\s+to\s+99th", re.I)),
    ("Next40", re.compile(r"50th\s+to\s+90th", re.I)),
    ("Bottom50", re.compile(r"bottom\s*50\s*%", re.I)),
]
_PERIOD = re.compile(r"\b(Q[1-4])\s+(\d{4})\b")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


class ParseError(ValueError):
    """Raised when the input text does not look like a FRED wealth table."""


def _match_group(label: str) -> str | None:
    for key, pattern in _GROUP_PATTERNS:
        if pattern.search(label):
            return key
    return None


def _clean_category(line: str) -> str:
    name = line.strip()
    name = re.sub(r"^share of\s+", "", name, flags=re.I)
    return name.strip()


def parse_fred_text(text: str, column: int = 0) -> tuple[pd.DataFrame, str]:
    """Parse FRED copy-pasted text.

    Parameters
    ----------
    text:
        Raw text as copied from the FRED table page.
    column:
        Which value column to use: 0 = latest, 1 = previous, 2 = year ago.

    Returns
    -------
    (shares, period)
        ``shares`` is a DataFrame indexed by asset/liability category with one
        column per group in :data:`GROUPS` (values in percent). ``period`` is the
        period label found in the data (e.g. ``"Q4 2024"``).
    """
    if column < 0:
        raise ValueError("column must be >= 0")

    data: dict[str, dict[str, float]] = {}
    periods: set[str] = set()
    category: str | None = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        period_match = _PERIOD.search(line)
        if period_match is None:
            # A header line: "Share of Total Assets" (FRED adds trailing tabs).
            if line.lower().startswith("share of"):
                category = _clean_category(line)
                data.setdefault(category, {})
            continue

        if category is None:
            raise ParseError(f"Data row found before any 'Share of ...' header: {line!r}")

        label = line[: period_match.start()]
        group = _match_group(label)
        if group is None:
            raise ParseError(f"Unrecognized wealth group in row: {line!r}")
        if group == "Top1":
            continue

        values = [float(v) for v in _NUMBER.findall(line[period_match.end():])]
        if column >= len(values):
            raise ParseError(
                f"Row has {len(values)} value(s), cannot use column {column}: {line!r}"
            )
        periods.add(f"{period_match.group(1)} {period_match.group(2)}")
        data[category][group] = values[column]

    data = {k: v for k, v in data.items() if v}
    if not data:
        raise ParseError("No 'Share of ...' tables found in input.")

    for cat, groups in data.items():
        missing = [g for g in GROUPS if g not in groups]
        if missing:
            raise ParseError(f"Category {cat!r} is missing groups: {', '.join(missing)}")

    shares = pd.DataFrame.from_dict(data, orient="index")[GROUPS]
    shares.index.name = "category"
    period = ", ".join(sorted(periods))
    return shares, period


def parse_fred_file(path: str | Path, column: int = 0) -> tuple[pd.DataFrame, str]:
    """Read and parse a text file. See :func:`parse_fred_text`."""
    return parse_fred_text(Path(path).read_text(encoding="utf-8"), column=column)
