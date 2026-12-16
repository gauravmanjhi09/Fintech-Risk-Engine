import numpy as np
import pandas as pd
import pytest

from app.risk.var import (historical_var, expected_shortfall,
                          parametric_var, monte_carlo_var)


def test_var_on_known_data():
    # P&L of -100 ... -1, then 0 ... 899 -> the worst 1% are the 10 lowest values
    pnl = pd.Series(np.arange(-100, 900), dtype=float)
    assert historical_var(pnl, 0.99) == pytest.approx(90.01, abs=0.1)


def test_es_is_at_least_var():
    rng = np.random.default_rng(0)
    pnl = pd.Series(rng.normal(0, 1000, 5000))
    assert expected_shortfall(pnl, 0.99) >= historical_var(pnl, 0.99)


def test_higher_confidence_means_higher_var():
    rng = np.random.default_rng(1)
    pnl = pd.Series(rng.normal(0, 1000, 5000))
    assert historical_var(pnl, 0.99) > historical_var(pnl, 0.95)

def test_parametric_matches_formula():
    pnl = pd.Series(np.random.default_rng(2).normal(0, 1000, 20000))
    # For a normal distribution with mean 0, 99% VaR is about 2.326 * std
    assert parametric_var(pnl, 0.99) == pytest.approx(2.326 * pnl.std(), rel=0.01)


def test_monte_carlo_close_to_parametric_for_normal_data():
    rng = np.random.default_rng(3)
    rets = pd.DataFrame(rng.normal(0, 0.01, (3000, 2)), columns=["A", "B"])
    values = pd.Series({"A": 1_000_000.0, "B": 1_000_000.0})
    pnl = (rets * values).sum(axis=1)
    assert monte_carlo_var(rets, values, 0.99) == pytest.approx(
        parametric_var(pnl, 0.99), rel=0.05
    )