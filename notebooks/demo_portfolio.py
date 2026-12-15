from app.data.loader import load_prices
from app.models.portfolio import Portfolio

prices = load_prices()
positions = {
    "RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
    "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000,
}
pf = Portfolio(positions, prices)

print(pf.summary())
print(f"\nTotal value: Rs {pf.value:,.0f}")
pnl = pf.pnl_history()
print(f"Worst historical day: Rs {pnl.min():,.0f} on {pnl.idxmin().date()}")
print(f"Best historical day : Rs {pnl.max():,.0f} on {pnl.idxmax().date()}")