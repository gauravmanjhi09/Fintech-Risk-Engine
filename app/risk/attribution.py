"""Risk attribution: which positions drive portfolio risk, and what-if trades."""
import numpy as np
import pandas as pd
from scipy.stats import norm

from app.models.portfolio import Portfolio
from app.risk.var import historical_var, expected_shortfall


def component_var_parametric(returns: pd.DataFrame, position_values: pd.Series,
                             confidence: float = 0.99):
    """Euler decomposition of parametric (normal) VaR using the covariance matrix.
    Component i = position value x marginal VaR. The components add up exactly to
    the total. Ignores the mean return, as is usual for 1-day VaR.
    Returns (components as a Series in rupees, total VaR)."""
    names = position_values.index
    v = position_values.values.astype(float)
    cov = returns[names].cov().values
    sigma = float(np.sqrt(v @ cov @ v))
    z = float(-norm.ppf(1 - confidence))
    marginal = z * (cov @ v) / sigma          # extra VaR per extra rupee in each stock
    return pd.Series(v * marginal, index=names), z * sigma


def component_es_historical(returns: pd.DataFrame, position_values: pd.Series,
                            confidence: float = 0.99):
    """Model-free decomposition of Expected Shortfall: on the portfolio's worst days,
    how much of the average loss came from each stock? Adds up exactly to ES.
    Returns (components as a Series in rupees, total ES)."""
    pos_pnl = returns[position_values.index] * position_values
    port = pos_pnl.sum(axis=1)
    cutoff = np.percentile(port, (1 - confidence) * 100)
    comp = -pos_pnl[port <= cutoff].mean()
    return comp, float(comp.sum())


def what_if_trade(positions: dict, ticker: str, shares: float, prices: pd.DataFrame,
                  confidence: float = 0.99) -> dict:
    """Risk before and after buying (shares > 0) or selling (shares < 0) a position."""
    new_pos = dict(positions)
    new_qty = new_pos.get(ticker, 0) + shares
    if new_qty < -1e-9:
        raise ValueError(f"Cannot sell {abs(shares):,.0f} shares of {ticker}: you hold "
                         f"{positions.get(ticker, 0):,.0f}")
    if new_qty <= 1e-9:
        new_pos.pop(ticker, None)
    else:
        new_pos[ticker] = new_qty
    if not new_pos:
        raise ValueError("The trade would leave an empty portfolio")

    def risk(pos):
        pf = Portfolio(pos, prices)
        pnl = pf.pnl_history()
        return {"value": pf.value, "var": historical_var(pnl, confidence),
                "es": expected_shortfall(pnl, confidence)}

    before, after = risk(positions), risk(new_pos)
    out = {"ticker": ticker, "shares": shares, "confidence": confidence,
           "before": before, "after": after,
           "delta_var": after["var"] - before["var"],
           "delta_es": after["es"] - before["es"],
           "delta_var_pct": (after["var"] / before["var"] - 1) * 100,
           "standalone_var": None, "diversification_benefit": None}
    if shares > 0:
        alone = risk({ticker: shares})["var"]
        out["standalone_var"] = alone
        out["diversification_benefit"] = alone - out["delta_var"]
    return out