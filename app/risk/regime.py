"""Market regime detection with a 3-state Gaussian HMM, plus regime-aware VaR."""
import logging

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from scipy.stats import norm

logging.getLogger("hmmlearn").setLevel(logging.ERROR)  # silence convergence chatter

REGIMES = ["CALM", "STRESSED", "CRISIS"]  # states are ordered by variance


def fit_hmm(returns_pct: np.ndarray, n_restarts: int = 5) -> GaussianHMM:
    """Fit a 3-state HMM on daily returns (in percent). Several random starts,
    keep the best, because HMM fitting can get stuck in poor solutions."""
    x = np.asarray(returns_pct, dtype=float).reshape(-1, 1)
    best, best_score = None, -np.inf
    for seed in range(n_restarts):
        m = GaussianHMM(n_components=3, covariance_type="diag", n_iter=200, random_state=seed)
        m.fit(x)
        score = m.score(x)
        if score > best_score:
            best, best_score = m, score
    return best


def filter_regimes(model: GaussianHMM, returns_pct: np.ndarray) -> np.ndarray:
    """Probability of each regime on each day, using ONLY data up to that day
    (forward algorithm, no look-ahead). Columns follow REGIMES (calm to crisis)."""
    x = np.asarray(returns_pct, dtype=float).reshape(-1, 1)
    k = model.n_components
    var = np.asarray(model.covars_).reshape(k, -1)[:, 0]
    order = np.argsort(var)                                   # low variance first
    emis = norm.pdf(x, loc=model.means_[:, 0], scale=np.sqrt(var))
    emis = np.maximum(emis, 1e-300)
    trans = model.transmat_

    out = np.empty((len(x), k))
    alpha = model.startprob_ * emis[0]
    out[0] = alpha / alpha.sum()
    for t in range(1, len(x)):
        alpha = (out[t - 1] @ trans) * emis[t]
        out[t] = alpha / alpha.sum()
    return out[:, order]


def regime_var_backtest(pnl: pd.Series, returns: pd.Series, confidence: float = 0.99,
                        first_fit: int = 750, refit_every: int = 250,
                        min_obs: int = 100, window: int = 500) -> pd.DataFrame:
    """Walk-forward comparison of three VaR methods, each using only past data:
       rolling_500 : historical VaR on the last 500 days (the old baseline)
       expanding   : historical VaR on all past days
       regime      : historical VaR on past days that FOLLOWED a day in today's regime
                     (the distribution of tomorrow's P&L given today's regime)
    The HMM is refitted every `refit_every` days on data up to that point."""
    p = pnl.values.astype(float)
    r = returns.reindex(pnl.index).values * 100
    n, q = len(p), (1 - confidence) * 100
    out = {k: np.full(n, np.nan) for k in ("rolling_500", "expanding", "regime")}
    used = np.full(n, -1)

    for start in range(first_fit, n, refit_every):
        end = min(start + refit_every, n)
        model = fit_hmm(r[:start])
        labels = filter_regimes(model, r[:end]).argmax(axis=1)
        for t in range(start, end):
            cur = labels[t - 1]                              # regime known at yesterday's close
            nxt = p[1:t][labels[:t - 1] == cur]              # P&L on days that followed a `cur` day
            sample = nxt if len(nxt) >= min_obs else p[:t]   # too few examples: use all past data
            out["regime"][t] = -np.percentile(sample, q)
            out["expanding"][t] = -np.percentile(p[:t], q)
            out["rolling_500"][t] = -np.percentile(p[max(0, t - window):t], q)
            used[t] = cur

    df = pd.DataFrame(out, index=pnl.index).iloc[first_fit:]
    df["regime_label"] = [REGIMES[i] for i in used[first_fit:]]
    return df