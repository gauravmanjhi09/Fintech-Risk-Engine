from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.backtest import (rolling_var, count_breaches,
                               kupiec_test, basel_zone)

prices = load_prices()
positions = {
    "RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
    "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000,
}
pnl = Portfolio(positions, prices).pnl_history()

for method in ("historical", "parametric"):
    var = rolling_var(pnl, method, 0.99, window=500)
    breaches = count_breaches(pnl, var)
    result = kupiec_test(int(breaches.sum()), len(breaches), 0.99)
    last250 = int(breaches.iloc[-250:].sum())
    print(f"\n{method.upper()}  (99% VaR)")
    print(result)
    print(f"Breaches in last 250 days: {last250} -> Basel zone: {basel_zone(last250)}")