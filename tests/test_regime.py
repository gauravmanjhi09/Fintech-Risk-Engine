import numpy as np
import pandas as pd

from app.risk.regime import fit_hmm, filter_regimes, regime_var_backtest


def synthetic(seed=0):
    rng = np.random.default_rng(seed)
    # calm (800 days), wild (200 days), calm again (400 days); values in percent
    return np.concatenate([rng.normal(0, 0.5, 800), rng.normal(0, 3.0, 200),
                           rng.normal(0, 0.5, 400)])


def test_filter_probs_are_valid():
    r = synthetic()
    p = filter_regimes(fit_hmm(r), r)
    assert p.shape == (len(r), 3)
    assert np.allclose(p.sum(axis=1), 1.0)


def test_wild_period_gets_a_higher_regime():
    r = synthetic()
    labels = filter_regimes(fit_hmm(r), r).argmax(axis=1)
    assert labels[800:1000].mean() > labels[:800].mean()


def test_filter_has_no_lookahead():
    r = synthetic()
    model = fit_hmm(r[:900])
    full = filter_regimes(model, r)
    t = 1000
    changed = r.copy()
    changed[t + 1:] = 10.0                      # change only the FUTURE
    assert np.allclose(full[t], filter_regimes(model, changed)[t])


def test_regime_backtest_output():
    r = synthetic()
    idx = pd.date_range("2018-01-01", periods=len(r), freq="B")
    pnl = pd.Series(r * 1000, index=idx)
    returns = pd.Series(r / 100, index=idx)
    res = regime_var_backtest(pnl, returns, 0.99, first_fit=300, refit_every=300)
    assert len(res) == len(r) - 300
    assert not res[["rolling_500", "expanding", "regime"]].isna().any().any()
    assert (res[["rolling_500", "expanding", "regime"]] > 0).all().all()