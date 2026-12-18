from app.data.loader import load_prices
from app.risk.varwalk import var_walk

prices = load_prices()
positions = {"RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
             "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000}


def show(title, w):
    print(f"\n{title}  ({w['start_date']} -> {w['end_date']})")
    print(f"  VaR {w['var_start']:>10,.0f} -> {w['var_end']:>10,.0f}   change {w['delta']:>+10,.0f}")
    for k, v in w["effects"].items():
        print(f"    {k:<12}{v:>+11,.0f}")


for days, name in [(1, "1 day"), (5, "1 week"), (21, "1 month")]:
    show(f"Latest, {name}", var_walk(prices, positions, 0.99, days_back=days))

show("COVID: 10 trading days to 23 Mar 2020",
     var_walk(prices, positions, 0.99, days_back=10, end="2020-03-23"))

show("Same, but you sold 1000 SBIN on the way",
     var_walk(prices, positions, 0.99, days_back=10, end="2020-03-23",
              prev_positions={**positions, "SBIN.NS": 3000}))