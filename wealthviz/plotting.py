"""Matplotlib charts for wealth-share tables."""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: we only write files
import matplotlib.pyplot as plt
import pandas as pd

from .groups import GROUP_COLORS, GROUP_LABELS, GROUPS

TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e6e6e6"
SURFACE = "#ffffff"
SOURCE_NOTE = "Source: Federal Reserve, Distributional Financial Accounts (via FRED)."
MIN_LABEL_SHARE = 3.0  # don't print values inside segments narrower than this (in %)

plt.rcParams.update(
    {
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


def _label_color(hex_color: str) -> str:
    """Pick dark or white text for legibility on a filled segment."""
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    lum = 0.2126 * r**2.2 + 0.7152 * g**2.2 + 0.0722 * b**2.2
    return TEXT if lum > 0.3 else "#ffffff"


def _style_share_axis(ax) -> None:
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)


def _legend(fig, ax) -> None:
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=len(GROUPS),
        frameon=False,
        bbox_to_anchor=(0.5, 0.93),
        handlelength=1.0,
        columnspacing=1.4,
        labelcolor=TEXT,
        title="Net worth percentile group",
        title_fontsize=9,
    )


def _stacked_barh(ax, shares: pd.DataFrame, height: float = 0.7) -> None:
    left = pd.Series(0.0, index=shares.index)
    y = range(len(shares))
    for group in GROUPS:
        values = shares[group]
        color = GROUP_COLORS[group]
        ax.barh(
            list(y), values, left=left, height=height, color=color,
            edgecolor=SURFACE, linewidth=2, label=GROUP_LABELS[group],
        )
        for yi, (v, l) in enumerate(zip(values, left)):
            if v >= MIN_LABEL_SHARE:
                ax.text(l + v / 2, yi, f"{v:.1f}", ha="center", va="center",
                        fontsize=8.5, color=_label_color(color))
        left = left + values
    ax.set_yticks(list(y), [textwrap.fill(str(c), 26) for c in shares.index])
    ax.invert_yaxis()


def plot_category(shares: pd.DataFrame, category: str, period: str, out_dir: Path) -> Path:
    """One 100% stacked bar showing how ``category`` is split across groups."""
    row = shares.loc[[category]]
    fig, ax = plt.subplots(figsize=(9, 2.6))
    _stacked_barh(ax, row, height=0.6)
    ax.set_yticks([])
    _style_share_axis(ax)
    fig.suptitle(f"Share of {category.lower()} held by each wealth group, {period}",
                 x=0.02, ha="left", fontsize=12, fontweight="bold", color=TEXT)
    _legend(fig, ax)
    fig.text(0.02, 0.02, SOURCE_NOTE, fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.025, right=0.965, top=0.62, bottom=0.25)
    path = Path(out_dir) / f"Share_of_{slugify(category)}_Distribution.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_overview(shares: pd.DataFrame, period: str, out_dir: Path) -> Path:
    """All categories in one chart: each row is a 100% stacked bar."""
    fig, ax = plt.subplots(figsize=(10, 0.46 * len(shares) + 2.0))
    _stacked_barh(ax, shares)
    _style_share_axis(ax)
    top = 1 - 1.25 / fig.get_figheight()
    fig.suptitle(f"Who holds U.S. household assets and liabilities, {period}",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TEXT)
    _legend(fig, ax)
    fig.text(0.02, 0.015, SOURCE_NOTE + " Values in % of the U.S. total for each row.",
             fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.24, right=0.97, top=top, bottom=0.55 / fig.get_figheight())
    path = Path(out_dir) / "Overview_All_Categories.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_timeseries(history: pd.DataFrame, category: str, out_dir: Path) -> Path:
    """Stacked area of each group's share of ``category`` over time (DFA data only)."""
    if category not in history.columns:
        raise ValueError(f"Unknown category {category!r}; choose from {list(history.columns[2:])}")
    wide = history.pivot(index="Date", columns="Category", values=category)[GROUPS]
    wide.index = pd.PeriodIndex(wide.index.str.replace(":", ""), freq="Q").to_timestamp()
    wide = wide.sort_index()

    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.stackplot(
        wide.index, [wide[g] for g in GROUPS],
        colors=[GROUP_COLORS[g] for g in GROUPS],
        labels=[GROUP_LABELS[g] for g in GROUPS],
        edgecolor=SURFACE, linewidth=1.5,
    )
    # Direct labels at the right edge, centred in each band.
    last = wide.iloc[-1]
    base = 0.0
    for g in GROUPS:
        ax.text(wide.index[-1], base + last[g] / 2, f"  {GROUP_LABELS[g]} {last[g]:.1f}%",
                va="center", ha="left", fontsize=8.5, color=TEXT)
        base += last[g]
    ax.set_xlim(wide.index[0], wide.index[-1])
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(lambda y, _: f"{y:.0f}%")
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    first, last_q = history["Date"].min(), history["Date"].max()
    fig.suptitle(f"Share of U.S. {category.lower()} by wealth group, {first.replace(':', ' ')}–{last_q.replace(':', ' ')}",
                 x=0.02, ha="left", fontsize=13, fontweight="bold", color=TEXT)
    fig.text(0.02, 0.015, SOURCE_NOTE, fontsize=7.5, color=TEXT_MUTED)
    fig.subplots_adjust(left=0.07, right=0.80, top=0.90, bottom=0.10)
    path = Path(out_dir) / f"Timeseries_{slugify(category)}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
