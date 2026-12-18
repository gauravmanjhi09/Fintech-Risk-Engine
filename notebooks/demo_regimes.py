"""Do the HMM regimes make sense, and does regime-aware VaR beat the baselines?"""
import numpy as np
import pandas as pd

from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.regime import fit_hmm, filter_regimes, regime_var_backtest, REGIMES
from app.risk.backtest import (count_breaches, kupiec_test,
                               christoffersen_independence)

prices = load_prices()
positions = {"RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
             "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000}
pnl = Portfolio(positions, prices).pnl_history()
nifty = prices["^NSEI"].pct_change().dropna().reindex(pnl.index)

# ---- Part 1: what do the regimes look like? (descriptive, fitted on all data) ----
r = nifty.values * 100
probs = filter_regimes(fit_hmm(r), r)
labels = pd.Series([REGIMES[i] for i in probs.argmax(axis=1)], index=pnl.index)

print("PART 1: regimes on the Nifty index (descriptive, in-sample)")
for name in REGIMES:
    m = labels == name
    print(f"  {name:<9} {m.mean():>6.1%} of days   "
          f"annualised vol {nifty[m].std() * np.sqrt(252) * 100:>5.1f}%   "
          f"mean daily return {nifty[m].mean() * 100:>6.3f}%")

print("\nShare of each year spent in each regime:")
tab = pd.crosstab(labels.index.year, labels, normalize="index")
print(tab.reindex(columns=REGIMES, fill_value=0).round(2))

mar = labels["2020-03-01":"2020-03-31"].value_counts()
print("\nMarch 2020 days by regime:", mar.to_dict())

# ---- Part 2: walk-forward race, 99% VaR ----
print("\nPART 2: walk-forward backtest (HMM refitted yearly, past data only)")
res = regime_var_backtest(pnl, nifty, 0.99)
rows = []
for col, name in [("rolling_500", "Historical 500d"),
                  ("expanding", "Historical expanding"),
                  ("regime", "Regime-aware")]:
    var = res[col]
    b = count_breaches(pnl, var)
    k = kupiec_test(int(b.sum()), len(b), 0.99)
    c = christoffersen_independence(b)
    rows.append({"method": name, "days": len(b), "breaches": int(b.sum()),
                 "expected": k["expected"], "kupiec_p": k["p_value"],
                 "christoffersen_p": c["p_value"],
                 "breaches_2020": int(b[b.index.year == 2020].sum()),
                 "avg_VaR": round(float(var.mean()))})
print(pd.DataFrame(rows).to_string(index=False))

print("\nRegime used for the VaR forecast, share of backtest days:")
print(res["regime_label"].value_counts(normalize=True).round(3))

print("\nBreach rate next day, by regime at yesterday's close:")
for col, name in [("expanding", "Historical expanding"), ("rolling_500", "Historical 500d")]:
    b = count_breaches(pnl, res[col])
    tab = pd.DataFrame({"breach": b, "regime": res["regime_label"]})
    tab = tab.groupby("regime")["breach"].agg(["mean", "sum", "count"]).reindex(REGIMES)
    print(f"\n{name}:")
    print(tab.round(3))