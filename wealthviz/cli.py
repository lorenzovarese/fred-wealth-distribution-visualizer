"""Command line interface: ``python -m wealthviz``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import dfa, plotting
from .parser import ParseError, parse_fred_file


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="wealthviz",
        description="Stacked bar charts of U.S. household wealth by wealth percentile (FRED / Fed DFA).",
    )
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--data_file", "--data-file", type=Path,
                     help="Text file with tables copied from the FRED release page.")
    src.add_argument("--fetch", action="store_true",
                     help="Download the latest Distributional Financial Accounts from the Federal Reserve.")
    p.add_argument("--output_dir", "--output-dir", type=Path, default=Path("charts"),
                   help="Where to write PNG files (default: ./charts).")
    p.add_argument("--date_column_index", "--date-column-index", type=int, default=0,
                   choices=[0, 1, 2],
                   help="With --data_file: 0 = latest, 1 = previous quarter, 2 = year ago.")
    p.add_argument("--quarter", help="With --fetch: quarter to plot, e.g. 2024:Q4 (default: latest).")
    p.add_argument("--timeseries", nargs="*", metavar="CATEGORY", default=None,
                   help="With --fetch: also plot shares over time (default category: 'Net worth').")
    p.add_argument("--no-composition", dest="composition", action="store_false",
                   help="With --fetch: skip the composition-within-group charts.")
    p.add_argument("--no-growth", dest="growth", action="store_false",
                   help="With --fetch: skip the real-growth charts (these also download CPI from FRED).")
    p.add_argument("--refresh", action="store_true", help="With --fetch: ignore the cached download.")
    return p


STOCKS = "Corporate equities and mutual fund shares"


def _growth_data():
    """Real net worth per household, average stock share and annual real growth."""
    real = dfa.deflate(dfa.net_worth_per_household(dfa.load_dfa_levels_detail()), dfa.load_cpi())
    share = dfa.average_share(dfa.load_dfa_levels(), STOCKS)
    first, last = real.index[0], real.index[-1]
    period_label = f"{first.year}–{last.year}"
    return real, share, dfa.annualized_growth(real), period_label


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.data_file and (args.quarter or args.timeseries is not None or args.refresh):
        print("error: --quarter, --timeseries and --refresh require --fetch", file=sys.stderr)
        return 2

    history = composition = growth = None
    try:
        if args.fetch:
            shares, period, history = dfa.load_dfa_shares(args.quarter, refresh=args.refresh)
            if args.composition:
                levels = dfa.load_dfa_levels()
                composition = dfa.composition_for_quarter(levels, args.quarter)
                composition_history = dfa.composition_history(levels)
            if args.growth:
                growth = _growth_data()
        else:
            shares, period = parse_fred_file(args.data_file, column=args.date_column_index)
    except (ParseError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)
    written = [plotting.plot_overview(shares, period, args.output_dir)]
    written += [plotting.plot_category(shares, c, period, args.output_dir) for c in shares.index]
    if composition is not None:
        written.append(plotting.plot_composition(*composition, args.output_dir))
        written.append(plotting.plot_allocation_dots(composition[0], composition[2], args.output_dir))
        written.append(plotting.plot_allocation_small_multiples(composition_history, args.output_dir))
    if growth is not None:
        real, share, rate, period_label = growth
        written.append(plotting.plot_growth_index(real, args.output_dir))
        written.append(plotting.plot_growth_vs_allocation(
            share, rate, "stocks & mutual funds", period_label, args.output_dir))
    if history is not None and args.timeseries is not None:
        for category in args.timeseries or ["Net worth"]:
            try:
                written.append(plotting.plot_timeseries(history, category, args.output_dir))
            except ValueError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 1

    print(f"Wrote {len(written)} chart(s) for {period} to {args.output_dir}/")
    for path in written:
        print(f"  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
