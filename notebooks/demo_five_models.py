from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.var import (historical_var, parametric_var, monte_carlo_var,
                          t_monte_carlo_var, garch_var)
from app.risk.model_risk import model_risk_score
from app.risk.backtest import rolling_var, count_breaches, christoffersen_independence

prices = load_prices()
positions = {"RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
             "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000}
pf = Portfolio(positions, prices)
pnl, rets = pf.pnl_history(), pf.asset_returns()

for c in (0.95, 0.99):
    models = {
        "historical": historical_var(pnl, c),
        "parametric": parametric_var(pnl, c),
        "monte_carlo": monte_carlo_var(rets, pf.position_values, c),
        "monte_carlo_t": t_monte_carlo_var(rets, pf.position_values, c),
        "garch": garch_var(pnl, pf.value, c),
    }
    print(f"\n{c:.0%} VaR")
    for k, v in models.items():
        print(f"  {k:<14}{v:>12,.0f}")
    print("  ", model_risk_score(models))

breaches = count_breaches(pnl, rolling_var(pnl, "historical", 0.99, 500))
print("\nChristoffersen (historical 99%):", christoffersen_independence(breaches))