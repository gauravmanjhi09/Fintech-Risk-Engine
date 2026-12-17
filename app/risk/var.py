"""Value at Risk and Expected Shortfall."""
import numpy as np
import pandas as pd
from scipy.stats import norm

from scipy.stats import norm, t as student_t
from arch import arch_model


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

def garch_var(pnl: pd.Series, portfolio_value: float, confidence: float = 0.99) -> float:
    """GARCH(1,1) with Student-t errors on portfolio returns.
    Forecasts tomorrow's volatility, so it reacts faster to crises than a long window."""
    r = pnl / portfolio_value * 100  # percent returns; arch fits better at this scale
    res = arch_model(r, mean="Constant", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
    sigma = float(np.sqrt(res.forecast(horizon=1).variance.values[-1, 0]))
    mu, nu = float(res.params["mu"]), float(res.params["nu"])
    q = student_t.ppf(1 - confidence, nu) * np.sqrt((nu - 2) / nu)  # unit-variance t quantile
    return float(-(mu + q * sigma) / 100 * portfolio_value)


def t_monte_carlo_var(returns: pd.DataFrame, position_values: pd.Series,
                      confidence: float = 0.99, df: int = 5,
                      n_sims: int = 100_000, seed: int = 42) -> float:
    """Monte Carlo with a multivariate Student-t: same covariance as the normal
    version, but fatter tails (extreme days are more likely)."""
    rng = np.random.default_rng(seed)
    mean = returns.mean().values
    cov = returns.cov().values
    z = rng.multivariate_normal(np.zeros(len(mean)), cov, size=n_sims)
    w = rng.chisquare(df, size=n_sims) / df
    sims = mean + z / np.sqrt(w)[:, None] * np.sqrt((df - 2) / df)
    pnl_sims = sims @ position_values.values
    return float(-np.percentile(pnl_sims, (1 - confidence) * 100))