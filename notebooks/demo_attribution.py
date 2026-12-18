from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.attribution import (component_var_parametric,
                                  component_es_historical, what_if_trade)
import pandas as pd

prices = load_prices()
positions = {"RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
             "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000}
pf = Portfolio(positions, prices)
rets, values = pf.asset_returns(), pf.position_values

for c in (0.95, 0.99):
    cv, tv = component_var_parametric(rets, values, c)
    ce, te = component_es_historical(rets, values, c)
    tab = pd.DataFrame({
        "weight_%": (values / values.sum() * 100).round(1),
        "VaR_share_%": (cv / cv.sum() * 100).round(1),
        "ES_share_%": (ce / ce.sum() * 100).round(1),
    })
    print(f"\n{c:.0%}  parametric VaR Rs {tv:,.0f}   historical ES Rs {te:,.0f}")
    print(tab.sort_values("VaR_share_%", ascending=False))

print("\nWhat if we add 500 HINDUNILVR (a defensive stock)?")
r = what_if_trade(positions, "HINDUNILVR.NS", 500, prices, 0.99)
for k in ("delta_var", "delta_var_pct", "standalone_var", "diversification_benefit"):
    print(f"  {k:<26}{r[k]:>14,.1f}")

print("\nWhat if we sell 1000 SBIN?")
r = what_if_trade(positions, "SBIN.NS", -1000, prices, 0.99)
print(f"  delta_var {r['delta_var']:,.0f}  ({r['delta_var_pct']:.1f}%)")