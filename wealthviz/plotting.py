"""Matplotlib charts for wealth-share tables."""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: we only write files
import matplotlib.dates
import matplotlib.ticker
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

from .groups import Breakdown, breakdown_for

TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"
SOURCE_NOTE = "Source: Federal Reserve, Distributional Financial Accounts (via FRED)."

ASSET_SHORT_LABELS = {
    "Real estate": "Real estate",
    "Consumer durables": "Consumer durables",
    "Corporate equities and mutual fund shares": "Stocks & mutual funds",
    "DB pension entitlements": "DB pensions",
    "DC pension entitlements": "DC pensions",
    "Unincorporated businesses": "Private businesses",
    "Other assets": "Other assets",
}

# Inter, the font of lorenzovarese.com, ships with the package (SIL OFL 1.1, fonts/OFL.txt)
# so every chart renders the same on any machine.
_FONT_DIR = Path(__file__).parent / "fonts"
for _font in sorted(_FONT_DIR.glob("*.ttf")):
    font_manager.fontManager.addfont(str(_font))

plt.rcParams.update(
    {
        "font.family": "Inter",
        "font.size": 10,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_MUTED,
        "xtick.color": TEXT_MUTED,
        "ytick.color": TEXT,
        "axes.titlecolor": TEXT,
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
    }
)


def slugify(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")


def _legend(fig, ax, b: Breakdown, y: float, labels: list[str] | None = None) -> None:
    handles, default = ax.get_legend_handles_labels()
    fig.legend(handles, labels or default, loc="upper left", ncol=len(handles), frameon=False,
               bbox_to_anchor=(0.012, y), handlelength=1.0, handletextpad=0.5,
               columnspacing=1.4, labelcolor=TEXT, fontsize=9)


def _header(fig, title: str, subtitle: str) -> None:
    h = fig.get_figheight()
    fig.suptitle(title, x=0.02, y=1 - 0.18 / h, ha="left", va="top", fontsize=13,
                 fontweight="bold", color=TEXT)
    fig.text(0.02, 1 - 0.55 / h, subtitle, ha="left", va="top", fontsize=9,
             color=TEXT_MUTED)


def _percent_axis(ax, xmax: float) -> None:
    ax.set_xlim(0, xmax)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    ax.xaxis.tick_top()
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color("#999999")
    ax.tick_params(axis="y", length=0, pad=8)
    ax.tick_params(axis="x", length=0, colors=TEXT_MUTED, labelsize=8.5)


def _grouped_barh(ax, data: pd.DataFrame, b: Breakdown, row_labels: list[str],
                  decimals: int = 1, bold_rows: frozenset[str] = frozenset(),
                  block_end: int | None = None) -> None:
    """Grouped horizontal bars: one cluster per row of ``data``, one bar per group.

    Every bar starts at zero, so all of them can be compared by length.
    """
    n = len(b.codes)
    slot = 0.84 / n
    rows = np.arange(len(data))
    for gi, group in enumerate(b.codes):
        y = rows + (gi - (n - 1) / 2) * slot
        values = data[group].to_numpy()
        ax.barh(y, values, height=slot * 0.86, color=b.colors[group], label=b.label(group))
        for yi, v in zip(y, values):
            ax.text(v, yi, f" {v:.{decimals}f}", ha="left", va="center", fontsize=7.5,
                    color=TEXT)
    for edge in rows[1:] - 0.5:  # hairline between clusters, a darker one after a block
        heavy = block_end is not None and edge == block_end - 0.5
        ax.axhline(edge, color="#999999" if heavy else GRID, linewidth=1.2 if heavy else 0.8,
                   zorder=0)
    ax.set_ylim(len(data) - 0.5, -0.5)
    ax.set_yticks(rows, row_labels)
    for label in ax.get_yticklabels():
        label.set_color(TEXT)
        if label.get_text() in bold_rows:
            label.set_fontweight("bold")


TOTAL_ROWS = frozenset({"Net worth", "Assets", "Liabilities"})


def plot_category(shares: pd.DataFrame, category: str, period: str, out_dir: Path) -> Path:
    """One bar per group: its share of the U.S. total of ``category``."""
    b = breakdown_for(shares.columns)
    row = shares.loc[category, b.codes]
    if not b.ordered:  # no natural order: largest first
        row = row.sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = np.arange(len(row))
    ax.bar(x, row.to_numpy(), width=0.62, color=[b.colors[g] for g in row.index])
    for xi, v in zip(x, row.to_numpy()):
        ax.text(xi, v, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.5, color=TEXT)
    ax.set_xticks(x, [b.label(g) for g in row.index])
    ax.set_ylim(0, max(row.max() * 1.15, 10))
    ax.yaxis.set_major_formatter(lambda y, _: f"{y:.0f}%")
    _clean_axes(ax, "y")
    ax.tick_params(axis="x", length=0, colors=TEXT)
    _header(fig, f"Share of U.S. {category.lower()} held by each {b.noun}, {period}",
            f"Each bar is the group's share of the U.S. total; the bars add up to 100%.")
    fig.text(0.02, 0.02, SOURCE_NOTE, fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.09, right=0.97, top=1 - 1.05 / 4.2, bottom=0.16)
    path = Path(out_dir) / f"Share_of_{slugify(category)}_Distribution.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_overview(shares: pd.DataFrame, period: str, out_dir: Path) -> Path:
    """All categories in one grouped bar chart, sorted by the share of the top group(s)."""
    b = breakdown_for(shares.columns)
    totals = [c for c in ("Net worth", "Assets", "Liabilities") if c in shares.index]
    items = shares.drop(index=totals)
    lead = items[b.codes[: b.lead]].sum(axis=1)
    data = pd.concat([shares.loc[totals], items.loc[lead.sort_values(ascending=False).index]])
    data = data[b.codes]
    n = len(b.codes)
    height = len(data) * (0.14 * n + 0.2) + 1.9
    fig, ax = plt.subplots(figsize=(10, height))
    labels = [ASSET_SHORT_LABELS.get(c, c) for c in data.index]
    _grouped_barh(ax, data, b, labels, bold_rows=TOTAL_ROWS,
                  block_end=len(totals) if totals and len(items) else None)
    _percent_axis(ax, min(100, float(np.ceil(data.values.max() / 10) * 10) + 5))
    _header(fig, f"Who holds U.S. household assets and liabilities, by {b.noun}, {period}",
            f"Share of the U.S. total held by each {b.noun}; each category adds up to 100%.\n"
            f"Totals first, then each asset and liability, sorted by the share held by "
            f"{b.lead_name}, highest first.")
    _legend(fig, ax, b, 1 - 1.0 / height)
    fig.text(0.02, 0.2 / height, SOURCE_NOTE, fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.2, right=0.97, top=1 - 1.7 / height, bottom=0.45 / height)
    path = Path(out_dir) / "Overview_All_Categories.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_timeseries(history: pd.DataFrame, category: str, out_dir: Path) -> Path:
    """One line per group: its share of ``category`` over time (DFA data only)."""
    if category not in history.columns:
        raise ValueError(f"Unknown category {category!r}; choose from {list(history.columns[2:])}")
    b = breakdown_for(history["Category"].unique())
    wide = history.pivot(index="Date", columns="Category", values=category)[b.codes]
    wide.index = pd.PeriodIndex(wide.index.str.replace(":", ""), freq="Q").to_timestamp()
    wide = wide.sort_index()

    fig, ax = plt.subplots(figsize=(10, 5.2))
    for g in b.codes:
        ax.plot(wide.index, wide[g], color=b.colors[g], linewidth=2, label=b.label(g))
    # End labels, nudged apart so they never overlap.
    top = float(np.ceil((wide.values.max() + 2) / 5) * 5)
    min_gap = top * 0.045
    placed: list[float] = []
    for g, value in wide.iloc[-1].sort_values().items():
        y = max(value, placed[-1] + min_gap) if placed else value
        placed.append(y)
        ax.text(wide.index[-1], y, f"  {b.label(g)} {value:.1f}%",
                va="center", ha="left", fontsize=8.5, color=TEXT)
    ax.set_xlim(wide.index[0], wide.index[-1])
    ax.set_ylim(0, top)
    ax.yaxis.set_major_formatter(lambda y, _: f"{y:.0f}%")
    _clean_axes(ax, "y")
    first, last_q = history["Date"].min(), history["Date"].max()
    fig.suptitle(f"Share of U.S. {category.lower()} by {b.noun}, {first.replace(':', ' ')}–{last_q.replace(':', ' ')}",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TEXT)
    fig.text(0.02, 0.015, SOURCE_NOTE + " At each date the groups add up to 100%.",
             fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.07, right=0.80, top=0.90, bottom=0.10)
    path = Path(out_dir) / f"Timeseries_{slugify(category)}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_composition(composition: pd.DataFrame, debt_ratio: pd.Series, period: str,
                     out_dir: Path) -> Path:
    """What each group's own assets are made of, as grouped bars per asset type.

    Asset types are sorted by how much more of its assets the first group holds in
    them than the last group, so the chart runs from "top-heavy" to "bottom-heavy".
    """
    b = breakdown_for(composition.index)
    data = composition.T[b.codes]
    first, last = b.codes[0], b.codes[-1]
    data = data.loc[(data[first] - data[last]).sort_values(ascending=False).index]
    n = len(b.codes)
    height = len(data) * (0.14 * n + 0.2) + 2.0
    fig, ax = plt.subplots(figsize=(10, height))
    _grouped_barh(ax, data, b, [ASSET_SHORT_LABELS.get(i, i) for i in data.index], decimals=0)
    _percent_axis(ax, min(100, float(np.ceil(data.values.max() / 10) * 10) + 5))
    _header(fig, f"What each {b.noun} owns: composition of its assets, {period}",
            f"Share of each group's own total assets; in brackets, its debt as a share of its assets.\n"
            f"Sorted by the gap between {b.label(first)} and {b.label(last)}, "
            f"from the types {b.label(first)} favor most to those {b.label(last)} favor most.")
    _legend(fig, ax, b, 1 - 1.0 / height,
            [f"{b.label(g)} (debt {debt_ratio[g]:.0f}%)" for g in b.codes])
    fig.text(0.02, 0.2 / height, SOURCE_NOTE, fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.2, right=0.97, top=1 - 1.7 / height, bottom=0.45 / height)
    path = Path(out_dir) / "Composition_Within_Groups.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _clean_axes(ax, grid_axis: str = "x") -> None:
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _group_legend(fig, ax, y: float, b: Breakdown) -> None:
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(labels), frameon=False,
               bbox_to_anchor=(0.5, y), handlelength=1.0, columnspacing=1.4,
               labelcolor=TEXT, title=b.title, title_fontsize=9)


def plot_allocation_dots(composition: pd.DataFrame, period: str, out_dir: Path) -> Path:
    """Dot plot: one row per asset type, one dot per group on a shared % axis."""
    b = breakdown_for(composition.index)
    items = list(composition.columns)
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(items) + 2.1))
    y = list(range(len(items)))
    for yi, item in enumerate(items):
        lo, hi = composition[item].min(), composition[item].max()
        ax.plot([lo, hi], [yi, yi], color="#cccccc", linewidth=2, zorder=1, solid_capstyle="round")
    for group in composition.index:
        ax.scatter(composition.loc[group], y, s=90, color=b.colors[group],
                   edgecolor=SURFACE, linewidth=1.5, zorder=3, label=b.label(group))
    # Label only the two ends of each range, in text colour.
    for yi, item in enumerate(items):
        col = composition[item]
        ax.text(col.max() + 1.2, yi, f"{col.max():.0f}%", va="center", ha="left",
                fontsize=8, color=TEXT_MUTED)
        if col.min() >= 2.5:
            ax.text(col.min() - 1.2, yi, f"{col.min():.0f}%", va="center", ha="right",
                    fontsize=8, color=TEXT_MUTED)
    ax.set_yticks(y, [ASSET_SHORT_LABELS.get(i, i) for i in items])
    ax.invert_yaxis()
    ax.set_xlim(0, min(100, composition.values.max() + 8))
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    ax.set_xlabel("Share of the group's total assets")
    _clean_axes(ax)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.suptitle(f"Portfolio mix by {b.noun}, {period}",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TEXT)
    _group_legend(fig, ax, 1 - 0.55 / fig.get_figheight(), b)
    fig.text(0.02, 0.015, SOURCE_NOTE + " Grey bar spans the lowest to highest group.",
             fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.17, right=0.97, top=1 - 1.45 / fig.get_figheight(),
                        bottom=0.95 / fig.get_figheight())
    path = Path(out_dir) / "Allocation_Dot_Plot.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_allocation_small_multiples(history: pd.DataFrame, out_dir: Path) -> Path:
    """One panel per asset type; one line per group (share of the group's own assets)."""
    items = list(dict.fromkeys(history.columns.get_level_values(0)))
    b = breakdown_for(history.columns.get_level_values(1))
    ncols = 4
    nrows = -(-(len(items) + 1) // ncols)  # one spare cell for the legend
    fig, axes = plt.subplots(nrows, ncols, figsize=(12, 3.0 * nrows + 1.0), sharex=True)
    axes = axes.ravel()
    for ax, item in zip(axes, items):
        panel = history[item]
        for group in b.codes:
            ax.plot(panel.index, panel[group], color=b.colors[group], linewidth=1.8,
                    label=b.label(group))
        ax.set_title(ASSET_SHORT_LABELS.get(item, item), loc="left", fontsize=10.5,
                     fontweight="bold", color=TEXT)
        ax.set_ylim(0, np.nanmax(panel.values) * 1.12)
        ax.yaxis.set_major_formatter(lambda y, _: f"{y:.0f}%")
        ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
        ax.xaxis.set_major_locator(matplotlib.dates.YearLocator(10))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
        ax.tick_params(labelsize=8.5)
        _clean_axes(ax, "y")
        ax.set_xlim(panel.index[0], panel.index[-1])
        ax.tick_params(axis="x", labelbottom=True)
    legend_ax = axes[len(items)]
    legend_ax.axis("off")
    handles, labels = axes[0].get_legend_handles_labels()
    legend_ax.legend(handles, labels, loc="center", frameon=False, labelcolor=TEXT,
                     title=textwrap.fill(b.title, 28), title_fontsize=9.5, fontsize=10)
    for ax in axes[len(items) + 1:]:
        ax.axis("off")
    first, last = history.index[0], history.index[-1]
    fig.suptitle(f"Portfolio mix over time by {b.noun}: share of each group's assets by type, "
                 f"{_quarter_label(first)}–{_quarter_label(last)}",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TEXT)
    note = SOURCE_NOTE + " Each panel has its own y-axis scale, starting at 0." \
        " Group averages; households move between groups over time."
    if history.attrs.get("masked"):
        note += (f"\nQuarters in which a group held under {history.attrs['min_asset_share']:g}% "
                 "of all household assets are hidden: the mix of a group that small is noise.")
    fig.text(0.02, 0.012, note, fontsize=7.5, color=TEXT_MUTED)
    bottom = (0.7 if history.attrs.get("masked") else 0.55) / fig.get_figheight()
    fig.subplots_adjust(left=0.05, right=0.98, top=1 - 0.75 / fig.get_figheight(),
                        bottom=bottom, hspace=0.45, wspace=0.22)
    path = Path(out_dir) / "Allocation_Over_Time_Small_Multiples.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


GROWTH_NOTE = ("Group averages, adjusted for inflation with CPI-U. Households move between "
               "groups over time,\nso this is not the path of the same families.")


def plot_growth_index(real_nwph: pd.DataFrame, out_dir: Path) -> Path:
    """Real net worth per household, each group indexed to 100 in the first quarter."""
    b = breakdown_for(real_nwph.columns)
    index = real_nwph / real_nwph.iloc[0] * 100
    first, last = real_nwph.index[0], real_nwph.index[-1]
    fig, ax = plt.subplots(figsize=(10, 5.4))
    ax.axhline(100, color="#bbbbbb", linewidth=1, zorder=1)
    for group in b.codes:
        ax.plot(index.index, index[group], color=b.colors[group], linewidth=2,
                label=b.label(group), zorder=2)
    # End labels, nudged apart so they never overlap.
    ends = index.iloc[-1].sort_values()
    min_gap = (index.values.max() - index.values.min()) * 0.045
    placed: list[float] = []
    for group, value in ends.items():
        y = max(value, placed[-1] + min_gap) if placed else value
        placed.append(y)
        dollars = real_nwph[group].iloc[-1]
        ax.text(last, y, f"  {b.label(group)}  ×{value / 100:.1f}  (${_short_dollars(dollars)})",
                va="center", ha="left", fontsize=8.5, color=TEXT)
    ax.set_xlim(first, last)
    ax.set_ylabel(f"Index, {_quarter_label(first)} = 100")
    _clean_axes(ax, "y")
    fig.suptitle(f"Real net worth per household by {b.noun}, {_quarter_label(first)}–{_quarter_label(last)}",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TEXT)
    fig.text(0.02, 0.015, f"{SOURCE_NOTE} {GROWTH_NOTE} Dollar values in {_quarter_label(last)} dollars.",
             fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.08, right=0.72, top=0.90, bottom=0.14)
    path = Path(out_dir) / "Growth_Real_Net_Worth_per_Household.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_growth_vs_allocation(share: pd.Series, growth: pd.Series, share_label: str,
                              period_label: str, out_dir: Path) -> Path:
    """Scatter: average allocation to one asset type vs real growth, one dot per group."""
    b = breakdown_for(share.index)
    fig, ax = plt.subplots(figsize=(8.5, 5.6))
    for group in b.codes:
        ax.scatter(share[group], growth[group], s=110, color=b.colors[group],
                   edgecolor=SURFACE, linewidth=1.5, zorder=3)
        ax.annotate(f"{b.label(group)}\n{share[group]:.0f}% → {growth[group]:.1f}%/yr",
                    (share[group], growth[group]), textcoords="offset points",
                    xytext=(9, -4), fontsize=8.5, color=TEXT, va="center")
    ax.set_xlim(0, share.max() * 1.3)
    ax.set_ylim(min(0, growth.min() * 1.2), max(growth.max() * 1.2, 0.5))
    ax.axhline(0, color="#bbbbbb", linewidth=1, zorder=1)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:g}%")
    ax.yaxis.set_major_formatter(lambda y, _: f"{y:g}%")
    ax.set_xlabel(f"Average share of assets in {share_label}, {period_label}")
    ax.set_ylabel("Real growth of net worth per household, per year")
    _clean_axes(ax, "both")
    fig.suptitle(f"Allocation to {share_label} vs. real wealth growth\nby {b.noun}, {period_label}",
                 x=0.02, ha="left", fontsize=12.5, fontweight="bold", color=TEXT)
    fig.text(0.02, 0.015,
             f"{len(b.codes)} groups only, and allocation also moves with wealth, income and age: "
             "this shows correlation, not cause.\n"
             f"{GROWTH_NOTE.replace(chr(10), ' ')}\n{SOURCE_NOTE}",
             fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.11, right=0.97, top=0.86, bottom=0.21)
    path = Path(out_dir) / f"Growth_vs_{slugify(share_label)}_Share.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _quarter_label(ts: pd.Timestamp) -> str:
    return f"{ts.year} Q{ts.quarter}"


def _short_dollars(x: float) -> str:
    for div, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "k")):
        if abs(x) >= div:
            return f"{x / div:.1f}{suffix}"
    return f"{x:.0f}"
