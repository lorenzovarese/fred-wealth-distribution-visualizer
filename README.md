# FRED Household Wealth Distribution Visualizer

[![tests](https://github.com/lorenzovarese/fred-wealth-distribution-visualizer/actions/workflows/tests.yml/badge.svg)](https://github.com/lorenzovarese/fred-wealth-distribution-visualizer/actions/workflows/tests.yml)

Charts showing how U.S. household assets and liabilities are split across wealth
percentile groups: the top 0.1%, the 99th–99.9th, the 90th–99th, the 50th–90th
and the bottom 50%.

The data comes from the Federal Reserve Board's **Distributional Financial Accounts
(DFA)**. The DFA spreads the aggregate household balance sheet from the Financial
Accounts of the United States (release **Z.1**) across the wealth distribution,
using the Survey of Consumer Finances. FRED republishes the same numbers as
[*Distribution of Household Wealth in the U.S. since 1989*](https://fred.stlouisfed.org/release/tables?rid=453&eid=813804#snid=813916).

## Screenshots

**Every category for the latest quarter** (`Overview_All_Categories.png`)

![Share of each asset and liability category held by each wealth group](docs/screenshots/Overview_All_Categories.png)

**Composition within each group: what each group's own assets are made of**
(`Composition_Within_Groups.png`, with debt as a % of assets on the right)

![Composition of assets within each wealth group](docs/screenshots/Composition_Within_Groups.png)

**Share of net worth since 1989** (`--timeseries "Net worth"`)

![Share of U.S. net worth by wealth group over time](docs/screenshots/Timeseries_Net_worth.png)

**Share of stocks and mutual funds since 1989** (`--timeseries "Corporate equities and mutual fund shares"`)

![Share of corporate equities and mutual fund shares by wealth group over time](docs/screenshots/Timeseries_Corporate_equities_and_mutual_fund_shares.png)

**One chart per category**

![Share of corporate equities and mutual fund shares held by each wealth group](docs/screenshots/Share_of_Corporate_equities_and_mutual_fund_shares_Distribution.png)

> The screenshots use the DFA release published in December 2026, whose latest
> quarter is Q2 2026. To regenerate them, run
> `python -m wealthviz --fetch --timeseries "Net worth" "Corporate equities and mutual fund shares" --output_dir docs/screenshots`.

## Features

* **`--fetch`**: downloads the latest DFA zip straight from the Federal Reserve. It
  needs no API key and caches the file in `~/.cache/wealthviz/`. It covers every
  quarter since 1989 Q3.
* **`--data_file`**: parses tables copied by hand from the FRED web page, so the
  original copy-and-paste workflow still works.
* Writes one 100% stacked bar per asset or liability category, plus an overview
  with all categories in one chart.
* Draws a **composition-within-group** chart that splits each group's own assets into
  real estate, stocks, pensions, private businesses and so on, and prints its debt as
  a percentage of its assets (with `--fetch`; computed from the DFA dollar amounts).
* Optional stacked-area charts showing how the shares change over time (with `--fetch`).
* Uses only the five groups that don't overlap. The "Top 1%" aggregate is skipped
  because it equals Top 0.1% + 99th–99.9th.
* Uses a colorblind-safe palette and prints values directly on the segments.

## Installation

Requires Python 3.10 or newer. All dependencies are declared in `pyproject.toml`.

```bash
git clone https://github.com/lorenzovarese/fred-wealth-distribution-visualizer.git
cd fred-wealth-distribution-visualizer
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .                   # add ".[dev]" for pytest
```

## Usage

### Option A: download from the Federal Reserve (recommended)

```bash
python -m wealthviz --fetch                                  # latest quarter
python -m wealthviz --fetch --quarter 2007:Q4                # a specific quarter
python -m wealthviz --fetch --timeseries                     # + net worth over time
python -m wealthviz --fetch --timeseries "Net worth" "Real estate" --output_dir out/
```

The categories available for `--timeseries` are: `Net worth`, `Assets`, `Real estate`,
`Consumer durables`, `Corporate equities and mutual fund shares`,
`DB pension entitlements`, `DC pension entitlements`, `Unincorporated businesses`,
`Other assets`, `Liabilities`, `Home mortgages`, `Consumer credit`, `Other liabilities`.

Add `--refresh` to ignore the cached download and fetch a new release. With
`--fetch`, the composition-within-group chart is always generated; skip it with
`--no-composition`.

### Option B: text copied from FRED

1. Open the [FRED table](https://fred.stlouisfed.org/release/tables?rid=453&eid=813804#snid=813916)
   and choose the *Percent of group total* view.
2. Copy the tables you want and paste them into a plain text file. Each table is a
   `Share of …` header followed by its `Held by the …` rows.
3. Run:

```bash
python -m wealthviz --data_file data/example_fred_paste.txt --output_dir charts/
```

`--date_column_index` picks the value column: `0` latest (the default), `1`
previous quarter, `2` year ago.

The expected format is in [`data/example_fred_paste.txt`](data/example_fred_paste.txt):

```
Share of Total Assets
Held by the Top 0.1% (99.9th to 100th Wealth Percentiles) 	Q4 2024 	12.4 	12.4 	12.1
Held by the 99th to 99.9th Wealth Percentiles 	Q4 2024 	15.6 	15.5 	15.3
Held by the Top 1% (99th to 100th Wealth Percentiles) 	Q4 2024 	28.00000 	27.90000 	27.40000
Held by the 90th to 99th Wealth Percentiles 	Q4 2024 	34.6 	34.7 	34.6
Held by the 50th to 90th Wealth Percentiles 	Q4 2024 	31.8 	31.8 	32.2
Held by the Bottom 50% (1st to 50th Wealth Percentiles) 	Q4 2024 	5.6 	5.5 	5.8
```

If a category is missing a group, or a row is in a format the parser doesn't
recognize, it stops with an error that quotes the line.

### Output

All PNGs go to `--output_dir` (default `./charts/`):

* `Overview_All_Categories.png`
* `Share_of_<Category>_Distribution.png`, one per category
* `Composition_Within_Groups.png`, only with `--fetch`
* `Timeseries_<Category>.png`, only with `--timeseries`

## Project layout

```
wealthviz/
  parser.py     # FRED copy-and-paste text -> DataFrame (categories x groups)
  dfa.py        # download / read the Federal Reserve DFA zip, composition maths
  plotting.py   # matplotlib charts
  cli.py        # argument parsing (python -m wealthviz)
tests/          # pytest suite (no network needed)
data/           # example input
docs/screenshots/
```

Run the tests with `pytest`.

## Ideas for later

* Composition within each group over time, for example how the top 0.1%'s stock
  share has changed since 1989.
* The other DFA breakdowns in the same zip: income, age, generation, education and race.
* Interactive charts (Plotly) or a small web front end.

## Further reading

* [Federal Reserve, Distributional Financial Accounts](https://www.federalreserve.gov/releases/z1/dataviz/dfa/)
* [Clustering the top 1%: asset analysis in R](https://www.freecodecamp.org/news/clustering-the-top-1-asset-analysis-in-r-6c529b382b42)
* [Visual Capitalist: the assets that make up people's wealth](https://www.visualcapitalist.com/chart-assets-make-wealth/)

## License

Licensed under the [Apache License, Version 2.0](LICENSE).
