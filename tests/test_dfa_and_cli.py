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
                        lambda q, refresh=False: (*dfa.shares_for_quarter(history, q), history))
    monkeypatch.setattr(dfa, "load_dfa_levels", lambda: levels_df)
    out = tmp_path / "charts"
    assert cli.main(["--fetch", "--timeseries", "--output_dir", str(out)]) == 0
    assert (out / "Composition_Within_Groups.png").exists()
    assert (out / "Timeseries_Net_worth.png").exists()
    assert (out / "Share_of_Real_estate_Distribution.png").exists()


def test_cli_rejects_fetch_only_flags_with_file(tmp_path):
    from tests.test_parser import EXAMPLE

    assert cli.main(["--data_file", str(EXAMPLE), "--quarter", "2024:Q4"]) == 2


def test_cli_reports_missing_file(tmp_path, capsys):
    assert cli.main(["--data_file", str(tmp_path / "nope.txt")]) == 1
    assert "error" in capsys.readouterr().err
