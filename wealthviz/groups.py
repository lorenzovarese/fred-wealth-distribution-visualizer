"""The five non-overlapping wealth percentile groups used by the DFA."""

# Canonical keys, from richest to poorest. These match the DFA CSV "Category" values.
GROUPS = ["TopPt1", "RemainingTop1", "Next9", "Next40", "Bottom50"]

GROUP_LABELS = {
    "TopPt1": "Top 0.1%",
    "RemainingTop1": "99th–99.9th",
    "Next9": "90th–99th",
    "Next40": "50th–90th",
    "Bottom50": "Bottom 50%",
}

# Validated categorical palette (adjacent-pair CVD-safe for stacked segments).
GROUP_COLORS = {
    "TopPt1": "#257de0",
    "RemainingTop1": "#f47230",
    "Next9": "#00b894",
    "Next40": "#f2a600",
    "Bottom50": "#ee7fac",
}
