import numpy as np
import pandas as pd
import pytest

from app.risk.varwalk import var_walk


def make_prices(seed=1, n=600):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2022-01-01", periods=n, freq="B")
    steps = 1 + rng.normal(0.0003, 0.01, (n, 3))
    return pd.DataFrame(100 * steps.cumprod(axis=0), index=idx, columns=["A", "B", "C"])


POS = {"A": 100, "B": 50, "C": 80}


def test_effects_add_up_exactly():
    w = var_walk(make_prices(), POS, 0.99, days_back=5)
    assert sum(w["effects"].values()) == pytest.approx(w["delta"])
    assert w["var_end"] - w["var_start"] == pytest.approx(w["delta"])


def test_effects_add_up_with_trades():
    prev = {"A": 200, "B": 50, "C": 80}
    w = var_walk(make_prices(), POS, 0.99, days_back=3, prev_positions=prev)
    assert sum(w["effects"].values()) == pytest.approx(w["delta"])
    assert w["effects"]["trades"] < 0          # we sold half of A, so trades cut risk


def test_no_trades_means_zero_trade_effect():
    assert var_walk(make_prices(), POS)["effects"]["trades"] == 0.0


def test_price_effect_is_zero_when_prices_unchanged():
    p = make_prices()
    p.iloc[-1] = p.iloc[-2]
    assert var_walk(p, POS, days_back=1)["effects"]["price_moves"] == pytest.approx(0.0, abs=1e-9)


def test_end_date_and_history_checks():
    p = make_prices()
    w = var_walk(p, POS, days_back=1, end=p.index[-50])
    assert w["end_date"] == p.index[-50].strftime("%Y-%m-%d")
    with pytest.raises(ValueError):
        var_walk(p.iloc[:200], POS)