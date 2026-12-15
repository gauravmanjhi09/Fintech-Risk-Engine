"""Portfolio: positions, valuation, weights and historical P&L."""
import pandas as pd


class Portfolio:
    def __init__(self, positions: dict, prices: pd.DataFrame):
        """positions: {ticker: quantity of shares}. prices: DataFrame of daily prices."""
        missing = [t for t in positions if t not in prices.columns]
        if missing:
            raise ValueError(f"No price data for: {missing}")
        self.positions = pd.Series(positions, dtype=float)
        self.prices = prices[self.positions.index]

    @property
    def latest_prices(self) -> pd.Series:
        return self.prices.iloc[-1]

    @property
    def position_values(self) -> pd.Series:
        """Rupee value of each position today."""
        return self.positions * self.latest_prices

    @property
    def value(self) -> float:
        return float(self.position_values.sum())

    @property
    def weights(self) -> pd.Series:
        return self.position_values / self.value

    def asset_returns(self) -> pd.DataFrame:
        """Simple (percentage) daily returns of each asset."""
        return self.prices.pct_change().dropna()

    def pnl_history(self) -> pd.Series:
        """What today's portfolio would have gained or lost on each past day (in rupees).
        This is the input to historical VaR."""
        return (self.asset_returns() * self.position_values).sum(axis=1)

    def summary(self) -> pd.DataFrame:
        return pd.DataFrame({
            "quantity": self.positions,
            "price": self.latest_prices.round(2),
            "value": self.position_values.round(0),
            "weight_%": (self.weights * 100).round(1),
        })