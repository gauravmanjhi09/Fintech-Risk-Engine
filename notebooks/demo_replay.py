import time

from app.data.loader import load_prices
from app.risk.replay import run_replay, SCENARIOS

prices = load_prices()
positions = {"RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
             "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000}


def rel(m):
    if m is None:
        return "never in this window"
    o = m["offset_days"]
    return f"{m['date']}  ({'worst day' if o == 0 else f'{abs(o)} days ' + ('before' if o < 0 else 'after')})"


for key, sc in SCENARIOS.items():
    t0 = time.time()
    res = run_replay(prices, positions, sc["start"], sc["end"], 0.99)
    s = res["summary"]
    print(f"\n=== {sc['name']}  {sc['start']} -> {sc['end']}  ({res['days']} days, {time.time() - t0:.0f}s)")
    print(f"  desk limit            Rs {res['limit']:,.0f}")
    print(f"  worst day             {s['worst_day']['date']}  P&L Rs {s['worst_day']['pnl']:,.0f}")
    print(f"  first CRISIS regime   {rel(s['first_crisis'])}")
    print(f"  first 1-day CRISIS    {rel(s['first_crisis_raw'])}")
    print(f"  first HIGH disagree.  {rel(s['first_high_disagreement'])}")
    print(f"  first limit breach    {rel(s['first_limit_breach'])}")
    print(f"  VaR breaches          {s['breaches']}   limit-breach days {s['limit_breach_days']}   crisis days {s['crisis_days']}")
    print("  events:")
    for e in res["events"][:12]:
        extra = {k: (round(v) if isinstance(v, float) else v) for k, v in e.items() if k not in ("i", "date", "kind")}
        print(f"    {e['date']}  {e['kind']:<13}{extra}")