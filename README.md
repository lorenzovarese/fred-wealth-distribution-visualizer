> **Archived.** This project now lives in [`apps/wealth-distribution/`](https://github.com/lorenzovarese/lorenzovaresecom/tree/main/apps/wealth-distribution) of [lorenzovarese/lorenzovaresecom](https://github.com/lorenzovarese/lorenzovaresecom), the repository for all of lorenzovarese.com. This repository is read-only and kept for its history.

# FRED Household Wealth Distribution Visualizer

[![tests](https://github.com/lorenzovarese/fred-wealth-distribution-visualizer/actions/workflows/tests.yml/badge.svg)](https://github.com/lorenzovarese/fred-wealth-distribution-visualizer/actions/workflows/tests.yml)

Charts showing how U.S. household assets and liabilities are split across wealth
percentile groups: the top 0.1%, the 99th–99.9th, the 90th–99th, the 50th–90th
and the bottom 50%. The same charts are also available by **income, age,
generation, education and race/ethnicity** (see [Other breakdowns](#other-breakdowns)).

**Results page:** <https://www.lorenzovarese.com/wealth-distribution/>

The data comes from the Federal Reserve Board's **Distributional Financial Accounts
(DFA)**. The DFA spreads the aggregate household balance sheet from the Financial
Accounts of the United States (release **Z.1**) across the wealth distribution,
using the Survey of Consumer Finances. FRED republishes the same numbers as
[*Distribution of Household Wealth in the U.S. since 1989*](https://fred.stlouisfed.org/release/tables?rid=453&eid=813804#snid=813916).

## Screenshots

**Portfolio mix by wealth group** (`Allocation_Dot_Plot.png`). Each row is one asset
type, with one dot per group on a shared axis, so the gaps between groups are easy to read.

![Dot plot of each wealth group's portfolio mix](docs/screenshots/Allocation_Dot_Plot.png)

**Portfolio mix over time** (`Allocation_Over_Time_Small_Multiples.png`). Each panel
is one asset type, with one line per group. Each panel has its own y-axis scale,
starting at 0.

![Small multiples of each group's portfolio mix over time](docs/screenshots/Allocation_Over_Time_Small_Multiples.png)

**Real net worth per household since 1989** (`Growth_Real_Net_Worth_per_Household.png`),
adjusted for inflation and indexed to 1989 Q3 = 100.

![Real net worth per household by wealth group over time](docs/screenshots/Growth_Real_Net_Worth_per_Household.png)

**Stock allocation vs. real growth** (`Growth_vs_stocks_mutual_funds_Share.png`)

![Average stock allocation against real growth of net worth per household](docs/screenshots/Growth_vs_stocks_mutual_funds_Share.png)

> **Read these as description, not advice.** Groups that held more stocks grew faster,
> but stock share also rises with wealth itself. Richer households can take more risk,
> and many became rich *through* equity they owned, so the link isn't causal. Each line
> is also a group average: households move between groups, so a line is not the path
> of the same families.

**Every category for the latest quarter** (`Overview_All_Categories.png`)

![Grouped bars of the share of each asset and liability category held by each wealth group](docs/screenshots/Overview_All_Categories.png)

**Composition within each group: what each group's own assets are made of**
(`Composition_Within_Groups.png`, with each group's debt as a % of its assets in the legend)

![Composition of assets within each wealth group](docs/screenshots/Composition_Within_Groups.png)

**Share of net worth since 1989** (`--timeseries "Net worth"`)

![Share of U.S. net worth by wealth group over time](docs/screenshots/Timeseries_Net_worth.png)

**Share of stocks and mutual funds since 1989** (`--timeseries "Corporate equities and mutual fund shares"`)

![Share of corporate equities and mutual fund shares by wealth group over time](docs/screenshots/Timeseries_Corporate_equities_and_mutual_fund_shares.png)

**One chart per category**

![Share of corporate equities and mutual fund shares held by each wealth group](docs/screenshots/Share_of_Corporate_equities_and_mutual_fund_shares_Distribution.png)

### Other breakdowns

**Real net worth per household by income group** (`--breakdown income`)

![Real net worth per household by income group over time](docs/screenshots/income_Growth_Real_Net_Worth_per_Household.png)

**What each education level owns** (`--breakdown education`)

![Composition of assets within each education level](docs/screenshots/education_Composition_Within_Groups.png)

**Portfolio mix over time by generation** (`--breakdown generation`)

![Small multiples of each generation's portfolio mix over time](docs/screenshots/generation_Allocation_Over_Time_Small_Multiples.png)

> The screenshots use the DFA release published in December 2026, whose latest
> quarter is Q2 2026, and CPI data up to November 2026. To regenerate them, run
> `python -m wealthviz --fetch --breakdown all --timeseries "Net worth" "Corporate equities and mutual fund shares" --output_dir charts`
> and copy the files you want into `docs/screenshots/`.

## Features

* **`--fetch`**: downloads the latest DFA zip straight from the Federal Reserve. It
  needs no API key and caches the file in `~/.cache/wealthviz/`. It covers every
  quarter since 1989 Q3.
* **`--data_file`**: parses tables copied by hand from the FRED web page, so the
  original copy-and-paste workflow still works.
* Uses no stacked charts: every bar and line starts from zero, so any two values can be
  compared by length or height alone.
* Writes one bar chart per asset or liability category (one bar per group), plus an
  overview with every category as grouped bars. The overview shows the totals first,
  then the items sorted by how much the top 1% hold (by net worth; the top group for
  other breakdowns), so it runs from private businesses and stocks to consumer credit.
* Draws a **composition-within-group** chart: grouped bars of each group's own assets by
  type (real estate, stocks, pensions, private businesses and so on), sorted from the
  types the top group favors most to those the bottom group favors most, with each
  group's debt as a percentage of its assets (with `--fetch`; computed from the DFA
  dollar amounts).
* Draws a **dot plot of the portfolio mix**, a compact view of the same data in
  which every group shares one axis.
* Draws **small multiples of the portfolio mix over time**: one panel per asset type,
  one line per group, from 1989 to the latest quarter.
* Draws **real wealth growth** charts (with `--fetch`). Net worth per household for each
  group is adjusted for inflation with CPI-U (series `CPIAUCSL`, downloaded from FRED
  with no key). One chart is a line chart indexed to the first quarter. The other is a
  scatter of average stock allocation against annual real growth.
* Optional line charts showing how each group's share changes over time (with `--fetch`).
* **`--breakdown`** groups households by net worth (the default), income, age,
  generation, education or race/ethnicity, and every `--fetch` chart works with each one.
* For net worth, uses only the five groups that don't overlap. The "Top 1%" aggregate is skipped
  because it equals Top 0.1% + 99th–99.9th.
* Uses a color-blind-safe palette (Okabe-Ito hues). Its order is checked so that every
  pair of groups stays distinct under simulated protanopia, deuteranopia and tritanopia,
  not only neighbouring ones, because groups also meet in dot plots, lines and scatters.
  Values and group names are printed next to the bars and lines, so color is never the
  only cue.
* Renders every chart in **Inter**, the font of lorenzovarese.com. The font ships with
  the package (SIL Open Font License, `wealthviz/fonts/OFL.txt`), so charts look the
  same on any machine.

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

Add `--refresh` to ignore the cached download and fetch a new release.

With `--fetch`, the composition charts (grouped bars, dot plot and small multiples) and
the growth charts are always generated. Skip them with `--no-composition` or
`--no-growth`. The growth charts also download CPI from FRED, cached in
`~/.cache/wealthviz/cpi.csv`.

#### Other breakdowns

```bash
python -m wealthviz --fetch --breakdown income               # or age, generation, education, race
python -m wealthviz --fetch --breakdown all --output_dir out/   # one subfolder per breakdown
```

| `--breakdown` | Groups (as defined by the Federal Reserve) |
|---|---|
| `networth` (default) | Top 0.1%, 99th–99.9th, 90th–99th, 50th–90th and bottom 50% by net worth |
| `income` | Top 1%, 80th–99th, 60th–80th, 40th–60th, 20th–40th and bottom 20% by income |
| `age` | Age of the household reference person: under 40, 40–54, 55–69, 70 and over |
| `generation` | Silent & earlier, baby boomers, Gen X, Millennials & later |
| `education` | College degree, some college, high school, no high school diploma |
| `race` | Race/ethnicity of the household reference person: White, Black, Hispanic, Other |

Two things are specific to some breakdowns:

* **Generation** has no growth charts, and the tool prints a note saying so.
  Generations are cohorts: Millennials head no households before the late 1990s, and
  Gen X heads very few in 1989, so "growth since 1989" would mostly measure aging.
* In the portfolio-mix-over-time chart, quarters in which a group holds under 1% of
  all household assets are hidden, because the mix of a group that small is mostly
  noise. This matters mainly for young generations, and the chart notes it whenever it
  happens.

The `--data_file` mode only understands the net-worth tables.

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

All PNGs go to `--output_dir` (default `./charts/`), or with `--breakdown all` to
one subfolder per breakdown (`charts/income/`, `charts/age/`, …):

* `Overview_All_Categories.png`
* `Share_of_<Category>_Distribution.png`, one per category
* `Composition_Within_Groups.png`, `Allocation_Dot_Plot.png` and
  `Allocation_Over_Time_Small_Multiples.png`, only with `--fetch`
* `Growth_Real_Net_Worth_per_Household.png` and `Growth_vs_stocks_mutual_funds_Share.png`,
  only with `--fetch` (not for `--breakdown generation`)
* `Timeseries_<Category>.png`, only with `--timeseries`

## Project layout

```
wealthviz/
  groups.py     # the six DFA breakdowns: group codes, labels, colours
  parser.py     # FRED copy-and-paste text -> DataFrame (categories x groups)
  dfa.py        # download / read the Federal Reserve DFA zip and FRED CPI; composition and growth maths
  plotting.py   # matplotlib charts
  cli.py        # argument parsing (python -m wealthviz)
tests/          # pytest suite (no network needed)
data/           # example input
docs/screenshots/
```

Run the tests with `pytest`.

## Static website (branch `static-website`)

`site/` is a one-page summary of the main results: one HTML file plus PNGs copied
from `docs/screenshots/`, with no build step. Its styling comes from the shared design
system on the live site (`https://www.lorenzovarese.com/styles.css`), linked by URL so
it stays in sync. Only a few page-specific rules are inlined, and they're built from that
stylesheet's tokens. The Inter web font is served without CORS headers, so a local
preview falls back to the system font; on lorenzovarese.com it loads normally. To
preview it locally:

```bash
python -m http.server -d site 8000   # then open http://localhost:8000
```

The page is published **from a local machine**, not from GitHub: Tophost's automatic IP
blocking rejects GitHub's runners (their addresses change on every run). GitHub Actions
only checks the code (`.github/workflows/tests.yml`: the pytest suite, and that every
file `site/index.html` references exists). To publish it to
`/htdocs/wealth-distribution/`, run this from a network where Tophost's FTP answers
(needs `lftp`):

```bash
bash scripts/deploy-local.sh --dry-run   # list uploads and deletions
bash scripts/deploy-local.sh             # check site/ and upload it
```

The mirror deletes only files inside that folder that are gone from `site/`. The password
comes from `FTP_PASSWORD`, a git-ignored `.env.local`, or a hidden prompt, and the script
uploads for real only from `main` / `static-website`.

To refresh the charts, regenerate them (see [Screenshots](#screenshots)) and copy
the PNGs used by `site/index.html` into `site/img/`.

## Ideas for later

* The detailed DFA tables (about 28 asset and liability items instead of 13).
* Interactive charts (Plotly) or a small web front end.

## Further reading

* [Federal Reserve, Distributional Financial Accounts](https://www.federalreserve.gov/releases/z1/dataviz/dfa/)
* [Clustering the top 1%: asset analysis in R](https://www.freecodecamp.org/news/clustering-the-top-1-asset-analysis-in-r-6c529b382b42)
* [Visual Capitalist: the assets that make up people's wealth](https://www.visualcapitalist.com/chart-assets-make-wealth/)

## License

Licensed under the [Apache License, Version 2.0](LICENSE).
