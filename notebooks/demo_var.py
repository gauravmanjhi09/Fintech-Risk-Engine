from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.var import historical_var, expected_shortfall

prices = load_prices()
positions = {
    "RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
    "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000,
}
pf = Portfolio(positions, prices)
pnl = pf.pnl_history()

for conf in (0.95, 0.99):
    var = historical_var(pnl, conf)
    es = expected_shortfall(pnl, conf)
    print(f"{conf:.0%}  VaR: Rs {var:>10,.0f} ({var / pf.value:.2%})   "
          f"ES: Rs {es:>10,.0f} ({es / pf.value:.2%})")