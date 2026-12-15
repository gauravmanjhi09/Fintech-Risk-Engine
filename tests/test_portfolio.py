import pandas as pd
import pytest

from app.models.portfolio import Portfolio


def make_prices():
    idx = pd.date_range("2024-01-01", periods=5)
    return pd.DataFrame(
        {"A": [100, 102, 101, 103, 104], "B": [50, 50, 51, 52, 51]}, index=idx
    )


def test_value_and_weights():
    pf = Portfolio({"A": 10, "B": 20}, make_prices())
    assert pf.value == 10 * 104 + 20 * 51
    assert abs(pf.weights.sum() - 1) < 1e-12


def test_pnl_history_last_day():
    pf = Portfolio({"A": 10, "B": 20}, make_prices())
    expected = 1040 * (104 / 103 - 1) + 1020 * (51 / 52 - 1)
    assert pf.pnl_history().iloc[-1] == pytest.approx(expected)


def test_missing_ticker_raises():
    with pytest.raises(ValueError):
        Portfolio({"ZZZ": 5}, make_prices())