import numpy as np
import pandas as pd
import pytest

from app.risk.var import historical_var, expected_shortfall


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