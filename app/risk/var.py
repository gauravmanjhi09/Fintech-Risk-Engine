"""Value at Risk and Expected Shortfall."""
import numpy as np
import pandas as pd


def historical_var(pnl: pd.Series, confidence: float = 0.99) -> float:
    """Loss (positive number, in rupees) that was exceeded on only
    (1 - confidence) of historical days."""
    return float(-np.percentile(pnl, (1 - confidence) * 100))


def expected_shortfall(pnl: pd.Series, confidence: float = 0.99) -> float:
    """Average loss on the days worse than the VaR cutoff (the 'tail')."""
    cutoff = np.percentile(pnl, (1 - confidence) * 100)
    tail = pnl[pnl <= cutoff]
    return float(-tail.mean())