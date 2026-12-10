import pandas as pd
import pytest

from wealthviz import cli, dfa
from wealthviz.groups import GROUPS


@pytest.fixture
def dfa_csv(tmp_path):
    rows = []
    for date, base in [("2024:Q4", 0.0), ("2025:Q1", 1.0)]:
        for group, nw in zip(GROUPS, [14, 17, 36, 30, 3]):
            rows.append({"Date": date, "Category": group, "Net worth": nw + base,
                         "Real estate": nw / 2})
    path = tmp_path / "dfa-networth-shares.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


@pytest.fixture
def levels_df():
    rows = []
    for date in ["2024:Q4", "2025:Q1"]:
        for i, group in enumerate(GROUPS):
            items = {c: float(10 * (j + 1) + i) for j, c in enumerate(dfa.ASSET_COMPONENTS)}
            assets = sum(items.values())
            rows.append({"Date": date, "Category": group, "Net worth": assets - 50 * i,
                         "Assets": assets, **items, "Liabilities": 50.0 * i})
    return pd.DataFrame(rows)


def test_composition_rows_sum_to_100(levels_df):
    composition, debt_ratio, period = dfa.composition_for_quarter(levels_df)
    assert period == "Q1 2025"
    assert list(composition.index) == GROUPS
    assert list(composition.columns) == dfa.ASSET_COMPONENTS
    assert composition.sum(axis=1).tolist() == pytest.approx([100.0] * 5)
    assert debt_ratio["TopPt1"] == 0.0
    assert debt_ratio["Bottom50"] == pytest.approx(200 / levels_df["Assets"].iloc[4] * 100)


def test_composition_unknown_quarter(levels_df):
    with pytest.raises(ValueError, match="not in data"):
        dfa.composition_for_quarter(levels_df, "1900:Q1")


def test_shares_for_latest_quarter(dfa_csv):
    df = dfa.read_dfa_shares(dfa_csv)
    shares, period = dfa.shares_for_quarter(df)
    assert period == "Q1 2025"
    assert list(shares.columns) == GROUPS
    assert shares.loc["Net worth", "TopPt1"] == 15.0


def test_shares_for_explicit_quarter(dfa_csv):
    df = dfa.read_dfa_shares(dfa_csv)
    shares, period = dfa.shares_for_quarter(df, "2024:Q4")
    assert period == "Q4 2024"
    assert shares.loc["Net worth", "Bottom50"] == 3.0


def test_unknown_quarter(dfa_csv):
    df = dfa.read_dfa_shares(dfa_csv)
    with pytest.raises(ValueError, match="not in data"):
        dfa.shares_for_quarter(df, "1900:Q1")


def test_cli_with_data_file(tmp_path, capsys):
    from tests.test_parser import EXAMPLE

    out = tmp_path / "charts"
    assert cli.main(["--data_file", str(EXAMPLE), "--output_dir", str(out)]) == 0
    names = sorted(p.name for p in out.glob("*.png"))
    assert names == ["Overview_All_Categories.png", "Share_of_Total_Assets_Distribution.png"]


def test_cli_with_fetch(tmp_path, monkeypatch, dfa_csv, levels_df):
    history = dfa.read_dfa_shares(dfa_csv)
    monkeypatch.setattr(dfa, "load_dfa_shares",
                        lambda q, refresh=False, **kw: (*dfa.shares_for_quarter(history, q), history))
    monkeypatch.setattr(dfa, "load_dfa_levels", lambda **kw: levels_df)
    out = tmp_path / "charts"
    assert cli.main(["--fetch", "--timeseries", "--no-growth", "--output_dir", str(out)]) == 0
    assert (out / "Composition_Within_Groups.png").exists()
    assert (out / "Allocation_Over_Time_Small_Multiples.png").exists()
    assert (out / "Timeseries_Net_worth.png").exists()
    assert (out / "Share_of_Real_estate_Distribution.png").exists()


def test_cli_rejects_fetch_only_flags_with_file(tmp_path):
    from tests.test_parser import EXAMPLE

    assert cli.main(["--data_file", str(EXAMPLE), "--quarter", "2024:Q4"]) == 2


def test_cli_reports_missing_file(tmp_path, capsys):
    assert cli.main(["--data_file", str(tmp_path / "nope.txt")]) == 1
    assert "error" in capsys.readouterr().err


@pytest.fixture
def detail_df():
    rows = []
    for date, mult in [("2000:Q1", 1.0), ("2010:Q1", 2.0)]:
        for i, group in enumerate(GROUPS):
            rows.append({"Date": date, "Category": group,
                         "Net worth": 1000.0 * (5 - i) * mult, "Household count": 1e3 * (i + 1)})
    return pd.DataFrame(rows)


@pytest.fixture
def cpi_csv(tmp_path):
    months = pd.date_range("2000-01-01", "2010-03-01", freq="MS")
    cpi = pd.Series(100.0, index=months)
    cpi[months >= "2010-01-01"] = 150.0
    path = tmp_path / "cpi.csv"
    cpi.rename_axis("observation_date").rename("CPIAUCSL").to_csv(path)
    return path


def test_net_worth_per_household(detail_df):
    nwph = dfa.net_worth_per_household(detail_df)
    assert list(nwph.columns) == GROUPS
    assert nwph.index[0] == pd.Timestamp("2000-01-01")
    assert nwph.loc["2000-01-01", "TopPt1"] == pytest.approx(5000 * 1e6 / 1e3)


def test_read_cpi_drops_sparse_quarters(tmp_path):
    path = tmp_path / "cpi.csv"
    path.write_text("observation_date,CPIAUCSL\n2025-07-01,1\n2025-08-01,2\n2025-09-01,3\n"
                    "2025-11-01,4\n2025-12-01,6\n2026-01-01,9\n")
    cpi = dfa.read_cpi(path)
    assert cpi.to_dict() == {pd.Timestamp("2025-07-01"): 2.0, pd.Timestamp("2025-10-01"): 5.0}


def test_deflate_and_growth(detail_df, cpi_csv):
    nominal = dfa.net_worth_per_household(detail_df)
    real = dfa.deflate(nominal, dfa.read_cpi(cpi_csv))
    # Nominal doubled while prices rose 50%: real growth is 4/3 over ten years,
    # expressed in end-period dollars.
    assert real.iloc[-1].tolist() == pytest.approx(nominal.iloc[-1].tolist())
    assert (real.iloc[-1] / real.iloc[0]).tolist() == pytest.approx([4 / 3] * 5)
    growth = dfa.annualized_growth(real)
    years = (real.index[-1] - real.index[0]).days / 365.25
    assert growth["Next9"] == pytest.approx(((4 / 3) ** (1 / years) - 1) * 100)


def test_deflate_requires_cpi_for_every_quarter(detail_df):
    with pytest.raises(ValueError, match="CPI missing"):
        dfa.deflate(dfa.net_worth_per_household(detail_df), pd.Series(dtype=float))


def test_average_share(levels_df):
    share = dfa.average_share(levels_df, "Real estate")
    assert list(share.index) == GROUPS
    assert share["TopPt1"] == pytest.approx(10 / levels_df["Assets"].iloc[0] * 100)


def test_cli_growth_charts(tmp_path, monkeypatch, dfa_csv, levels_df, detail_df, cpi_csv):
    history = dfa.read_dfa_shares(dfa_csv)
    monkeypatch.setattr(dfa, "load_dfa_shares",
                        lambda q, refresh=False, **kw: (*dfa.shares_for_quarter(history, q), history))
    monkeypatch.setattr(dfa, "load_dfa_levels", lambda **kw: levels_df)
    monkeypatch.setattr(dfa, "load_dfa_levels_detail", lambda **kw: detail_df)
    monkeypatch.setattr(dfa, "load_cpi", lambda: dfa.read_cpi(cpi_csv))
    out = tmp_path / "charts"
    assert cli.main(["--fetch", "--output_dir", str(out)]) == 0
    for name in ["Allocation_Dot_Plot.png", "Growth_Real_Net_Worth_per_Household.png",
                 "Growth_vs_stocks_mutual_funds_Share.png"]:
        assert (out / name).exists(), name


def test_composition_history_matches_snapshot(levels_df):
    history = dfa.composition_history(levels_df)
    assert list(history.index) == [pd.Timestamp("2024-10-01"), pd.Timestamp("2025-01-01")]
    assert list(history.columns.get_level_values(0).unique()) == dfa.ASSET_COMPONENTS
    snapshot, _, _ = dfa.composition_for_quarter(levels_df, "2025:Q1")
    for item in dfa.ASSET_COMPONENTS:
        assert history[item].iloc[-1].tolist() == pytest.approx(snapshot[item].tolist())


def test_composition_history_hides_tiny_groups(levels_df):
    tiny = levels_df.copy()
    rows = (tiny["Category"] == "Bottom50") & (tiny["Date"] == "2024:Q4")
    tiny.loc[rows, dfa.ASSET_COMPONENTS] = 0.001
    tiny.loc[rows, "Assets"] = 0.007
    history = dfa.composition_history(tiny)
    assert history.attrs["masked"] is True
    assert history[("Real estate", "Bottom50")].isna().tolist() == [True, False]
    assert dfa.composition_history(levels_df).attrs["masked"] is False


# --- other breakdowns -------------------------------------------------------

import zipfile

from wealthviz.groups import AGE, BREAKDOWNS, GENERATION, NETWORTH, breakdown_for


def test_breakdown_for_identifies_each_breakdown():
    for b in BREAKDOWNS.values():
        assert breakdown_for(reversed(b.codes)) is b
    with pytest.raises(ValueError, match="Unknown set"):
        breakdown_for(["TopPt1", "Black"])


def test_every_breakdown_fits_the_palette():
    for b in BREAKDOWNS.values():
        assert len(b.colors) == len(b.codes)


def _age_zip(tmp_path):
    rows = []
    for date in ["2024:Q4", "2025:Q1"]:
        for i, code in enumerate(AGE.codes):
            rows.append({"Date": date, "Category": code, "Net worth": 25.0, "Assets": 25.0})
    path = tmp_path / "dfa.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("dfa-age-shares.csv", pd.DataFrame(rows).to_csv(index=False))
    return path


def test_read_other_breakdown_from_zip(tmp_path):
    df = dfa.read_dfa_shares(_age_zip(tmp_path), AGE)
    shares, period = dfa.shares_for_quarter(df)
    assert list(shares.columns) == AGE.codes  # breakdown order, not file order
    assert period == "Q1 2025"


def test_reading_wrong_breakdown_member_fails(tmp_path):
    with pytest.raises(KeyError):
        dfa.read_dfa_shares(_age_zip(tmp_path), NETWORTH)


def test_cli_rejects_breakdown_with_data_file():
    from tests.test_parser import EXAMPLE

    assert cli.main(["--data_file", str(EXAMPLE), "--breakdown", "age"]) == 2


def test_cli_skips_growth_for_generation(tmp_path, monkeypatch, capsys):
    rows = [{"Date": "2025:Q1", "Category": c, "Net worth": 25.0, "Assets": 25.0}
            for c in GENERATION.codes]
    history = pd.DataFrame(rows)
    monkeypatch.setattr(dfa, "load_dfa_shares",
                        lambda q, refresh=False, **kw: (*dfa.shares_for_quarter(history, q), history))
    monkeypatch.setattr(dfa, "load_cpi", lambda: pytest.fail("CPI must not be downloaded"))
    out = tmp_path / "charts"
    assert cli.main(["--fetch", "--breakdown", "generation", "--no-composition",
                     "--output_dir", str(out)]) == 0
    assert "skipping growth charts for 'generation'" in capsys.readouterr().err
    assert not list(out.glob("Growth_*"))


def test_cli_all_breakdowns_write_subfolders(tmp_path, monkeypatch):
    def fake_shares(q, refresh=False, breakdown=NETWORTH):
        rows = [{"Date": "2025:Q1", "Category": c, "Net worth": 10.0} for c in breakdown.codes]
        history = pd.DataFrame(rows)
        return (*dfa.shares_for_quarter(history, q), history)

    monkeypatch.setattr(dfa, "load_dfa_shares", fake_shares)
    out = tmp_path / "charts"
    assert cli.main(["--fetch", "--breakdown", "all", "--no-composition", "--no-growth",
                     "--output_dir", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == sorted(BREAKDOWNS)
    assert (out / "race" / "Share_of_Net_worth_Distribution.png").exists()
