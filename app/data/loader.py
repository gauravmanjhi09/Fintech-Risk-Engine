"""Market data loader: download, cache, clean and compute returns."""
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

CACHE_DIR = Path("data/cache")
CACHE_FILE = CACHE_DIR / "nifty_prices.csv"

# Yahoo Finance uses the .NS suffix for NSE stocks
NIFTY_TICKERS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
    "HINDUNILVR.NS", "ITC.NS", "SBIN.NS", "BHARTIARTL.NS", "KOTAKBANK.NS",
    "LT.NS", "AXISBANK.NS", "ASIANPAINT.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "TITAN.NS", "BAJFINANCE.NS", "NESTLEIND.NS", "WIPRO.NS", "ONGC.NS",
]
BENCHMARK = "^NSEI"  # Nifty 50 index


def download_prices(tickers, start="2015-01-01", end=None) -> pd.DataFrame:
    """Download adjusted close prices from Yahoo Finance."""
    raw = yf.download(
        tickers, start=start, end=end, auto_adjust=True, progress=False
    )
    if raw.empty:
        raise RuntimeError("No data downloaded. Check your internet or tickers.")
    prices = raw["Close"]
    if isinstance(prices, pd.Series):  # happens when only one ticker is given
        prices = prices.to_frame(tickers[0])
    return prices


def clean_prices(prices: pd.DataFrame, max_missing: float = 0.05) -> pd.DataFrame:
    """Drop badly missing tickers, fill small gaps, drop leftover empty rows."""
    missing_ratio = prices.isna().mean()
    bad = missing_ratio[missing_ratio > max_missing].index.tolist()
    if bad:
        print(f"Dropping tickers with >{max_missing:.0%} missing data: {bad}")
        prices = prices.drop(columns=bad)

    prices = prices.sort_index()
    prices = prices.ffill(limit=3)  # fill gaps of up to 3 days (holidays)
    prices = prices.dropna(how="any")
    return prices


def load_prices(refresh: bool = False, start: str = "2015-01-01") -> pd.DataFrame:
    """Return clean prices. Uses the local cache unless refresh=True."""
    if CACHE_FILE.exists() and not refresh:
        return pd.read_csv(CACHE_FILE, index_col=0, parse_dates=True)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    prices = download_prices(NIFTY_TICKERS + [BENCHMARK], start=start)
    prices = clean_prices(prices)
    prices.to_csv(CACHE_FILE)
    return prices


def compute_returns(prices: pd.DataFrame, log: bool = True) -> pd.DataFrame:
    """Daily returns. Log returns by default."""
    if log:
        return np.log(prices / prices.shift(1)).dropna()
    return prices.pct_change().dropna()


if __name__ == "__main__":
    prices = load_prices()
    returns = compute_returns(prices)
    print("Prices shape :", prices.shape)
    print("Date range   :", prices.index.min().date(), "to", prices.index.max().date())
    print("Tickers      :", list(prices.columns))
    print("\nLast 3 rows of returns:")
    print(returns.tail(3).round(4))