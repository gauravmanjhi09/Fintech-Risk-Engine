import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from app.models.portfolio import Portfolio
from app.risk.attribution import (component_var_parametric,
                                  component_es_historical, what_if_trade)
from app.risk.var import historical_var, expected_shortfall


def make_returns(seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(0, 0.01, (2000, 3)), columns=["A", "B", "C"])


def make_prices(seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2022-01-01", periods=600, freq="B")
    steps = 1 + rng.normal(0.0003, 0.01, (600, 3))
    return pd.DataFrame(100 * steps.cumprod(axis=0), index=idx, columns=["A", "B", "C"])


def test_parametric_components_sum_to_total():
    rets = make_returns()
    values = pd.Series({"A": 1e6, "B": 2e6, "C": 5e5})
    comp, total = component_var_parametric(rets, values, 0.99)
    cov = rets.cov().values
    v = values.values
    expected = -norm.ppf(0.01) * np.sqrt(v @ cov @ v)
    assert comp.sum() == pytest.approx(total)
    assert total == pytest.approx(expected)


def test_es_components_sum_to_portfolio_es():
    rets = make_returns()
    values = pd.Series({"A": 1e6, "B": 2e6, "C": 5e5})
    comp, total = component_es_historical(rets, values, 0.99)
    port = (rets * values).sum(axis=1)
    assert total == pytest.approx(expected_shortfall(port, 0.99))
    assert comp.sum() == pytest.approx(total)


def test_hedging_asset_has_negative_component():
    rng = np.random.default_rng(2)
    a = rng.normal(0, 0.01, 3000)
    rets = pd.DataFrame({"A": a, "B": -0.5 * a + rng.normal(0, 0.002, 3000)})
    values = pd.Series({"A": 1e6, "B": 1e6})
    comp, _ = component_var_parametric(rets, values, 0.99)
    assert comp["B"] < 0 < comp["A"]


def test_what_if_matches_manual_portfolio():
    prices = make_prices()
    res = what_if_trade({"A": 100, "B": 50}, "C", 80, prices, 0.99)
    manual = historical_var(Portfolio({"A": 100, "B": 50, "C": 80}, prices).pnl_history(), 0.99)
    assert res["after"]["var"] == pytest.approx(manual)
    assert res["delta_var"] == pytest.approx(res["after"]["var"] - res["before"]["var"])


def test_cannot_sell_more_than_held():
    with pytest.raises(ValueError):
        what_if_trade({"A": 100}, "A", -150, make_prices(), 0.99)