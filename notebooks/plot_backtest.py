"""Chart of daily P&L vs the -99% VaR line, with breaches in red."""
import matplotlib.pyplot as plt

from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.backtest import rolling_var, count_breaches

prices = load_prices()
positions = {
    "RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
    "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000,
}
pnl = Portfolio(positions, prices).pnl_history()

var = rolling_var(pnl, "historical", 0.99, window=500)
breaches = count_breaches(pnl, var)
actual = pnl.loc[var.index]

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(actual.index, actual / 1e5, color="lightgray", linewidth=0.6, label="Daily P&L")
ax.plot(var.index, -var / 1e5, color="navy", linewidth=1.2, label="-99% VaR (historical)")
ax.scatter(actual.index[breaches.values], actual[breaches.values] / 1e5,
           color="red", s=16, zorder=3, label=f"Breaches ({int(breaches.sum())})")
ax.set_title("Historical 99% VaR backtest")
ax.set_ylabel("Rs lakh")
ax.legend()
plt.tight_layout()
plt.savefig("docs/backtest_historical.png", dpi=120)

print("Breaches per year:")
print(breaches.groupby(breaches.index.year).sum())