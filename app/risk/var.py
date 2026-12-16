"""Value at Risk and Expected Shortfall."""
import numpy as np
import pandas as pd
from scipy.stats import norm


def historical_var(pnl: pd.Series, confidence: float = 0.99) -> float:
    """Loss (positive number, in rupees) that was exceeded on only
    (1 - confidence) of historical days."""
    return float(-np.percentile(pnl, (1 - confidence) * 100))


def expected_shortfall(pnl: pd.Series, confidence: float = 0.99) -> float:
    """Average loss on the days worse than the VaR cutoff (the 'tail')."""
    cutoff = np.percentile(pnl, (1 - confidence) * 100)
    tail = pnl[pnl <= cutoff]
    return float(-tail.mean())

def parametric_var(pnl: pd.Series, confidence: float = 0.99) -> float:
    """Assumes P&L is normally distributed: VaR = -(mean + z * std)."""
    mu, sigma = pnl.mean(), pnl.std()
    z = norm.ppf(1 - confidence)  # negative number, e.g. -2.33 for 99%
    return float(-(mu + z * sigma))


def monte_carlo_var(returns: pd.DataFrame, position_values: pd.Series,
                    confidence: float = 0.99, n_sims: int = 100_000,
                    seed: int = 42) -> float:
    """Simulate many possible next days using the historical mean and
    covariance of asset returns, then take the percentile of simulated P&L."""
    rng = np.random.default_rng(seed)
    mean = returns.mean().values
    cov = returns.cov().values
    sims = rng.multivariate_normal(mean, cov, size=n_sims)
    pnl_sims = sims @ position_values.values
    return float(-np.percentile(pnl_sims, (1 - confidence) * 100))