from pathlib import Path

import pytest

from wealthviz.groups import GROUPS
from wealthviz.parser import ParseError, parse_fred_file, parse_fred_text

EXAMPLE = Path(__file__).resolve().parent.parent / "data" / "example_fred_paste.txt"


def test_parses_example_file():
    shares, period = parse_fred_file(EXAMPLE)
    assert period == "Q4 2024"
    assert list(shares.columns) == GROUPS
    assert list(shares.index) == ["Total Assets"]
    assert shares.loc["Total Assets"].tolist() == [12.4, 15.6, 34.6, 31.8, 5.6]


def test_top1_aggregate_is_excluded():
    shares, _ = parse_fred_file(EXAMPLE)
    assert "Top1" not in shares.columns
    assert shares.loc["Total Assets"].sum() == pytest.approx(100.0)


@pytest.mark.parametrize("column,expected", [(1, 12.4), (2, 12.1)])
def test_column_selection(column, expected):
    shares, _ = parse_fred_file(EXAMPLE, column=column)
    assert shares.loc["Total Assets", "TopPt1"] == expected


def test_column_out_of_range():
    with pytest.raises(ParseError, match="cannot use column 3"):
        parse_fred_file(EXAMPLE, column=3)


def test_multiple_categories():
    text = EXAMPLE.read_text() + EXAMPLE.read_text().replace("Total Assets", "Real Estate")
    shares, _ = parse_fred_text(text)
    assert list(shares.index) == ["Total Assets", "Real Estate"]


def test_missing_group_is_an_error():
    text = "\n".join(l for l in EXAMPLE.read_text().splitlines() if "Bottom 50" not in l)
    with pytest.raises(ParseError, match="missing groups: Bottom50"):
        parse_fred_text(text)


def test_row_before_header_is_an_error():
    with pytest.raises(ParseError, match="before any"):
        parse_fred_text("Held by the Bottom 50% \tQ4 2024 \t5.6")


def test_empty_input_is_an_error():
    with pytest.raises(ParseError, match="No 'Share of"):
        parse_fred_text("nothing useful here")
