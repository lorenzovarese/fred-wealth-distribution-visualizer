"""Visualize the distribution of U.S. household wealth across wealth percentiles.

Data comes from the Federal Reserve's Distributional Financial Accounts (DFA),
which FRED republishes as "Distribution of Household Wealth in the U.S. since 1989".
"""

from .groups import BREAKDOWNS, GROUP_LABELS, GROUPS, Breakdown
from .parser import parse_fred_text, parse_fred_file
from .dfa import composition_for_quarter, load_dfa_levels, load_dfa_shares

__all__ = [
    "BREAKDOWNS",
    "Breakdown",
    "GROUPS",
    "GROUP_LABELS",
    "parse_fred_text",
    "parse_fred_file",
    "load_dfa_shares",
    "load_dfa_levels",
    "composition_for_quarter",
]
__version__ = "0.1.0"
