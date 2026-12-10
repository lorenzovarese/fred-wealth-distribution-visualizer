"""Command line interface: ``python -m wealthviz``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import dfa, plotting
from .groups import BREAKDOWNS, NETWORTH, Breakdown
from .parser import ParseError, parse_fred_file

STOCKS = "Corporate equities and mutual fund shares"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="wealthviz",
        description="Charts of U.S. household wealth by wealth, income, age, generation, "
                    "education or race (FRED / Federal Reserve DFA).",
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
    p.add_argument("--breakdown", default=NETWORTH.key, choices=[*BREAKDOWNS, "all"],
                   help="With --fetch: how to group households (default: networth). "
                        "'all' writes one subfolder per breakdown.")
    p.add_argument("--quarter", help="With --fetch: quarter to plot, e.g. 2024:Q4 (default: latest).")
    p.add_argument("--timeseries", nargs="*", metavar="CATEGORY", default=None,
                   help="With --fetch: also plot shares over time (default category: 'Net worth').")
    p.add_argument("--no-composition", dest="composition", action="store_false",
                   help="With --fetch: skip the composition-within-group charts.")
    p.add_argument("--no-growth", dest="growth", action="store_false",
                   help="With --fetch: skip the real-growth charts (these also download CPI from FRED).")
    p.add_argument("--refresh", action="store_true", help="With --fetch: ignore the cached download.")
    return p


def _growth_data(breakdown: Breakdown):
    """Real net worth per household, average stock share and annual real growth."""
    detail = dfa.load_dfa_levels_detail(breakdown=breakdown)
    real = dfa.deflate(dfa.net_worth_per_household(detail), dfa.load_cpi())
    share = dfa.average_share(dfa.load_dfa_levels(breakdown=breakdown), STOCKS)
    first, last = real.index[0], real.index[-1]
    period_label = f"{first.year}–{last.year}"
    return real, share, dfa.annualized_growth(real), period_label


def _fetch_charts(args, breakdown: Breakdown, out_dir: Path, refresh: bool) -> tuple[list[Path], str]:
    """Generate every chart for one breakdown from the DFA download."""
    shares, period, history = dfa.load_dfa_shares(args.quarter, refresh=refresh, breakdown=breakdown)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = [plotting.plot_overview(shares, period, out_dir)]
    written += [plotting.plot_category(shares, c, period, out_dir) for c in shares.index]

    if args.composition:
        levels = dfa.load_dfa_levels(breakdown=breakdown)
        composition, debt_ratio, comp_period = dfa.composition_for_quarter(levels, args.quarter)
        written.append(plotting.plot_composition(composition, debt_ratio, comp_period, out_dir))
        written.append(plotting.plot_allocation_dots(composition, comp_period, out_dir))
        written.append(plotting.plot_allocation_small_multiples(dfa.composition_history(levels), out_dir))

    if args.growth:
        if breakdown.growth_comparable:
            real, share, rate, period_label = _growth_data(breakdown)
            written.append(plotting.plot_growth_index(real, out_dir))
            written.append(plotting.plot_growth_vs_allocation(
                share, rate, "stocks & mutual funds", period_label, out_dir))
        else:
            print(f"note: skipping growth charts for '{breakdown.key}': {breakdown.note}",
                  file=sys.stderr)

    if args.timeseries is not None:
        for category in args.timeseries or ["Net worth"]:
            written.append(plotting.plot_timeseries(history, category, out_dir))
    return written, period


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    fetch_only = (args.quarter or args.timeseries is not None or args.refresh
                  or args.breakdown != NETWORTH.key)
    if args.data_file and fetch_only:
        print("error: --breakdown, --quarter, --timeseries and --refresh require --fetch",
              file=sys.stderr)
        return 2

    try:
        if args.fetch:
            keys = list(BREAKDOWNS) if args.breakdown == "all" else [args.breakdown]
            written: list[Path] = []
            for i, key in enumerate(keys):
                out_dir = args.output_dir / key if args.breakdown == "all" else args.output_dir
                paths, period = _fetch_charts(args, BREAKDOWNS[key], out_dir,
                                              refresh=args.refresh and i == 0)
                written += paths
        else:
            shares, period = parse_fred_file(args.data_file, column=args.date_column_index)
            args.output_dir.mkdir(parents=True, exist_ok=True)
            written = [plotting.plot_overview(shares, period, args.output_dir)]
            written += [plotting.plot_category(shares, c, period, args.output_dir)
                        for c in shares.index]
    except (ParseError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Wrote {len(written)} chart(s) for {period} to {args.output_dir}/")
    for path in written:
        print(f"  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
