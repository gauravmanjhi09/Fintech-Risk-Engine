"""Backtesting: count VaR breaches and test whether the count is plausible."""
import numpy as np
import pandas as pd
# from scipy.stats import chi2, norm
from scipy.special import xlogy
from scipy.stats import chi2, norm



def rolling_var(pnl: pd.Series, method: str = "historical",
                confidence: float = 0.99, window: int = 500) -> pd.Series:
    """VaR for each day, using only the previous `window` days of P&L."""
    out = {}
    for i in range(window, len(pnl)):
        hist = pnl.iloc[i - window:i]
        if method == "historical":
            var = -np.percentile(hist, (1 - confidence) * 100)
        elif method == "parametric":
            var = -(hist.mean() + norm.ppf(1 - confidence) * hist.std())
        else:
            raise ValueError("method must be 'historical' or 'parametric'")
        out[pnl.index[i]] = var
    return pd.Series(out)


def count_breaches(pnl: pd.Series, var: pd.Series) -> pd.Series:
    """True on days when the actual loss was bigger than that day's VaR."""
    aligned = pnl.loc[var.index]
    return (-aligned) > var


def kupiec_test(n_breaches: int, n_days: int, confidence: float = 0.99) -> dict:
    """Kupiec proportion-of-failures test.
    Null hypothesis: the true breach rate equals 1 - confidence."""
    p = 1 - confidence
    x, n = n_breaches, n_days
    if x == 0:
        lr = -2 * n * np.log(1 - p)
    else:
        phat = x / n
        lr = -2 * (
            (n - x) * np.log(1 - p) + x * np.log(p)
            - (n - x) * np.log(1 - phat) - x * np.log(phat)
        )
    p_value = 1 - chi2.cdf(lr, df=1)
    return {"breaches": x, "days": n, "expected": round(n * p, 1),
            "LR": round(float(lr), 3), "p_value": round(float(p_value), 4),
            "reject_model": bool(p_value < 0.05)}


def basel_zone(n_breaches: int) -> str:
    """Basel traffic light for 99% VaR over 250 days."""
    if n_breaches <= 4:
        return "green"
    if n_breaches <= 9:
        return "yellow"
    return "red"

def christoffersen_independence(breaches: pd.Series) -> dict:
    """Tests whether breaches are independent over time.
    Null hypothesis: a breach today does not make a breach tomorrow more likely."""
    h = breaches.astype(int).values
    n00 = n01 = n10 = n11 = 0
    for a, b in zip(h[:-1], h[1:]):
        if a == 0 and b == 0: n00 += 1
        elif a == 0 and b == 1: n01 += 1
        elif a == 1 and b == 0: n10 += 1
        else: n11 += 1
    pi01 = n01 / (n00 + n01) if (n00 + n01) else 0.0
    pi11 = n11 / (n10 + n11) if (n10 + n11) else 0.0
    pi = (n01 + n11) / (n00 + n01 + n10 + n11)
    ll_indep = xlogy(n00 + n10, 1 - pi) + xlogy(n01 + n11, pi)
    ll_markov = (xlogy(n00, 1 - pi01) + xlogy(n01, pi01)
                 + xlogy(n10, 1 - pi11) + xlogy(n11, pi11))
    lr = float(max(0.0, -2 * (ll_indep - ll_markov)))
    p_value = float(1 - chi2.cdf(lr, df=1))
    return {"LR": round(lr, 3), "p_value": round(p_value, 4),
            "reject_independence": bool(p_value < 0.05),
            "back_to_back_breaches": int(n11)}