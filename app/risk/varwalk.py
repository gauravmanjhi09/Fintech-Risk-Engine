"""VaR walk: why did portfolio risk change between two dates?
Parametric VaR = z * sqrt(v' C v), where v are position values and C is built from
volatilities and correlations. Each cause is changed from its old to its new state."""
from itertools import permutations

import numpy as np
import pandas as pd
from scipy.stats import norm

FACTORS = ("price_moves", "volatility", "correlation")


def _var(values, vol, corr, z):
    cov = np.outer(vol, vol) * corr
    return float(z * np.sqrt(values @ cov @ values))


def _risk_inputs(rets: pd.DataFrame, t, window: int):
    w = rets.loc[:t].iloc[-window:]
    cov = np.atleast_2d(np.cov(w.values, rowvar=False))
    vol = np.sqrt(np.diag(cov))
    return vol, cov / np.outer(vol, vol)


def var_walk(prices: pd.DataFrame, positions: dict, confidence: float = 0.99,
             days_back: int = 1, window: int = 250, prev_positions: dict | None = None,
             end=None) -> dict:
    """Split the change in parametric VaR between two dates into its causes.
    positions: holdings at the end date. prev_positions: holdings at the start date
    (omit if unchanged). end: optional end date, default is the latest day."""
    if end is not None:
        prices = prices.loc[:pd.Timestamp(end)]
    prev = dict(positions if prev_positions is None else prev_positions)
    names = sorted(set(positions) | set(prev))
    missing = [n for n in names if n not in prices.columns]
    if missing:
        raise ValueError(f"No price data for: {missing}")

    px = prices[names]
    rets = px.pct_change().dropna()
    if len(rets) <= days_back:
        raise ValueError("Not enough history for that comparison")
    t1, t0 = rets.index[-1], rets.index[-1 - days_back]
    if len(rets.loc[:t0]) < window:
        raise ValueError(f"Need at least {window} days of history before the start date")

    z = float(-norm.ppf(1 - confidence))
    q_now = np.array([positions.get(n, 0.0) for n in names], dtype=float)
    q_old = np.array([prev.get(n, 0.0) for n in names], dtype=float)
    p0, p1 = px.loc[t0].values, px.loc[t1].values
    vol0, corr0 = _risk_inputs(rets, t0, window)
    vol1, corr1 = _risk_inputs(rets, t1, window)

    var_start = _var(q_old * p0, vol0, corr0, z)
    var_base = _var(q_now * p0, vol0, corr0, z)      # after trades, before the market moves
    trades = var_base - var_start

    def value(active):
        v = q_now * (p1 if "price_moves" in active else p0)
        vol = vol1 if "volatility" in active else vol0
        corr = corr1 if "correlation" in active else corr0
        return _var(v, vol, corr, z)

    effects = dict.fromkeys(FACTORS, 0.0)
    orders = list(permutations(FACTORS))
    for order in orders:                             # average over every ordering
        active, last = set(), var_base
        for f in order:
            active.add(f)
            cur = value(active)
            effects[f] += cur - last
            last = cur
    effects = {f: e / len(orders) for f, e in effects.items()}

    var_end = value(set(FACTORS))
    return {"confidence": confidence, "days_back": days_back, "window": window,
            "start_date": t0.strftime("%Y-%m-%d"), "end_date": t1.strftime("%Y-%m-%d"),
            "var_start": var_start, "var_end": var_end, "delta": var_end - var_start,
            "effects": {"trades": trades, **effects}}