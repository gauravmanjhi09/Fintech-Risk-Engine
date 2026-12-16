from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.var import (historical_var, parametric_var,
                          monte_carlo_var, expected_shortfall)

prices = load_prices()
positions = {
    "RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
    "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000,
}
pf = Portfolio(positions, prices)
pnl = pf.pnl_history()

for conf in (0.95, 0.99):
    h = historical_var(pnl, conf)
    p = parametric_var(pnl, conf)
    m = monte_carlo_var(pf.asset_returns(), pf.position_values, conf)
    print(f"{conf:.0%}  Historical: {h:>9,.0f}   Parametric: {p:>9,.0f}   Monte Carlo: {m:>9,.0f}")