"""Visualize the distribution of U.S. household wealth across wealth percentiles.

Data comes from the Federal Reserve's Distributional Financial Accounts (DFA),
which FRED republishes as "Distribution of Household Wealth in the U.S. since 1989".
"""

from .groups import GROUPS, GROUP_LABELS
from .parser import parse_fred_text, parse_fred_file
from .dfa import load_dfa_shares

__all__ = [
    "GROUPS",
    "GROUP_LABELS",
    "parse_fred_text",
    "parse_fred_file",
    "load_dfa_shares",
]
__version__ = "0.1.0"
