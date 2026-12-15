"""Quick look at prices and returns."""
import matplotlib.pyplot as plt

from app.data.loader import load_prices, compute_returns

prices = load_prices()
returns = compute_returns(prices)

# 1. Normalised prices (everything starts at 100)
norm = prices / prices.iloc[0] * 100
norm[["^NSEI", "RELIANCE.NS", "HDFCBANK.NS", "TCS.NS"]].plot(figsize=(11, 5))
plt.title("Normalised prices (start = 100)")
plt.ylabel("Index level")
plt.tight_layout()
plt.savefig("docs/prices.png", dpi=120)

# 2. Nifty daily returns with the biggest drops
nifty = returns["^NSEI"]
nifty.plot(figsize=(11, 4), linewidth=0.6)
plt.title("Nifty 50 daily log returns")
plt.tight_layout()
plt.savefig("docs/nifty_returns.png", dpi=120)

# 3. Summary numbers
print("Worst 5 Nifty days:")
print(nifty.nsmallest(5).round(4))
print("\nAnnualised volatility (%):")
print((returns.std() * (252 ** 0.5) * 100).round(1).sort_values())

# 4. Stale-price check: share of days with exactly zero return
print("\nShare of zero-return days (%):")
print(((returns == 0).mean() * 100).round(2).sort_values(ascending=False).head(5))