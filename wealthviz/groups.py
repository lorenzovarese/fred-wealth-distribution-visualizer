"""Population breakdowns published in the Distributional Financial Accounts (DFA)."""

from __future__ import annotations

from dataclasses import dataclass, field

# Colour-blind-safe categorical palette (Okabe-Ito hues, black softened to #333333),
# in fixed slot order. Groups meet as any pair (dots, lines, scatter), so the order is
# chosen so that the first 4, 5 and 6 slots keep EVERY pair apart under simulated
# protan-, deutan- and tritanopia (worst pair, OKLab x100: 13.1 for up to five groups,
# 8.6 for six). Near-black sits in slot 5 so it never fills a large stacked area.
PALETTE = ["#0072B2", "#E69F00", "#56B4E9", "#D55E00", "#333333", "#009E73"]


@dataclass(frozen=True)
class Breakdown:
    """One way of splitting U.S. households into groups.

    ``groups`` maps the DFA ``Category`` code to a display label, in plotting order.
    """

    key: str                      # file infix: dfa-<key>-shares.csv
    title: str                    # legend title, e.g. "Net worth percentile group"
    noun: str                     # used in chart titles: "by <noun>"
    groups: dict[str, str]
    growth_comparable: bool = True  # False when groups are cohorts that start near zero
    note: str = ""
    ordered: bool = True          # groups have a natural order (keep it in bar charts)
    lead: int = 1                 # overview rows are sorted by the share of the first `lead` groups
    lead_label: str = ""          # how to name those groups; default: the first group's label

    @property
    def codes(self) -> list[str]:
        return list(self.groups)

    @property
    def colors(self) -> dict[str, str]:
        return dict(zip(self.groups, PALETTE))

    def label(self, code: str) -> str:
        return self.groups[code]

    @property
    def lead_name(self) -> str:
        return self.lead_label or self.label(self.codes[0])


NETWORTH = Breakdown(
    key="networth",
    title="Net worth percentile group",
    noun="wealth group",
    groups={
        "TopPt1": "Top 0.1%",
        "RemainingTop1": "99th–99.9th",
        "Next9": "90th–99th",
        "Next40": "50th–90th",
        "Bottom50": "Bottom 50%",
    },
    lead=2,
    lead_label="the top 1%",
)

INCOME = Breakdown(
    key="income",
    title="Income percentile group",
    noun="income group",
    groups={
        "pct99to100": "Top 1%",
        "pct80to99": "80th–99th",
        "pct60to80": "60th–80th",
        "pct40to60": "40th–60th",
        "pct20to40": "20th–40th",
        "pct00to20": "Bottom 20%",
    },
)

AGE = Breakdown(
    key="age",
    title="Age of household reference person",
    noun="age group",
    groups={
        "ageunder40": "Under 40",
        "age40to54": "40–54",
        "age55to69": "55–69",
        "age70plus": "70 and over",
    },
)

GENERATION = Breakdown(
    key="generation",
    title="Generation of household reference person",
    noun="generation",
    groups={
        "Silent": "Silent & earlier",
        "BabyBoom": "Baby boomers",
        "GenX": "Gen X",
        "Millennial": "Millennials & later",
    },
    growth_comparable=False,
    note=("Generations are cohorts: Millennials head no households before the late 1990s "
          "and Gen X very few in 1989, so growth since 1989 mostly reflects aging."),
)

EDUCATION = Breakdown(
    key="education",
    title="Education of household reference person",
    noun="education level",
    groups={
        "College": "College degree",
        "SomeCollege": "Some college",
        "HS": "High school",
        "NoHS": "No high school",
    },
)

RACE = Breakdown(
    key="race",
    title="Race/ethnicity of household reference person",
    noun="race/ethnicity",
    groups={
        "White": "White",
        "Black": "Black",
        "Hispanic": "Hispanic",
        "Other": "Other",
    },
    ordered=False,
)

BREAKDOWNS: dict[str, Breakdown] = {
    b.key: b for b in (NETWORTH, INCOME, AGE, GENERATION, EDUCATION, RACE)
}

# Backwards-compatible aliases for the net-worth breakdown.
GROUPS = NETWORTH.codes
GROUP_LABELS = dict(NETWORTH.groups)
GROUP_COLORS = NETWORTH.colors


def breakdown_for(codes) -> Breakdown:
    """Identify the breakdown whose group codes are exactly ``codes`` (any order)."""
    wanted = set(codes)
    for breakdown in BREAKDOWNS.values():
        if wanted == set(breakdown.codes):
            return breakdown
    raise ValueError(f"Unknown set of DFA groups: {sorted(wanted)}")
