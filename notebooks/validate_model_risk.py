"""Does a high model-disagreement score come before VaR breaches?"""
import warnings

import pandas as pd

from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.var import (historical_var, parametric_var, monte_carlo_var,
                          t_monte_carlo_var, garch_var)
from app.risk.model_risk import model_risk_score

warnings.filterwarnings("ignore")
WINDOW, STEP, HORIZON, CONF = 500, 5, 5, 0.99

prices = load_prices()
positions = {"RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
             "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000}
pf = Portfolio(positions, prices)
pnl, rets, values = pf.pnl_history(), pf.asset_returns(), pf.position_values

rows = []
for i in range(WINDOW, len(pnl) - HORIZON, STEP):
    p, r = pnl.iloc[i - WINDOW:i], rets.iloc[i - WINDOW:i]
    models = {
        "historical": historical_var(p, CONF),
        "parametric": parametric_var(p, CONF),
        "monte_carlo": monte_carlo_var(r, values, CONF, n_sims=20_000),
        "monte_carlo_t": t_monte_carlo_var(r, values, CONF, n_sims=20_000),
        "garch": garch_var(p, pf.value, CONF),
    }
    future = pnl.iloc[i:i + HORIZON]
    rows.append({
        "date": pnl.index[i],
        "spread": model_risk_score(models)["spread"],
        "breach_next": bool((-future > models["historical"]).any()),
    })

df = pd.DataFrame(rows).set_index("date")
cut = df["spread"].quantile(0.75)
high, rest = df[df["spread"] >= cut], df[df["spread"] < cut]

print(f"Windows tested: {len(df)} (every {STEP} days, {df.index.min().date()} to {df.index.max().date()})")
print(f"Windows followed by a breach within {HORIZON} days: {int(df['breach_next'].sum())}")
print(f"\nHigh disagreement (top 25%, spread >= {cut:.1%}): "
      f"breach rate {high['breach_next'].mean():.1%}  (n={len(high)})")
print(f"All other windows                              : "
      f"breach rate {rest['breach_next'].mean():.1%}  (n={len(rest)})")

levels = pd.cut(df["spread"], [0, 0.20, 0.38, 9], labels=["LOW", "MEDIUM", "HIGH"])
print("\nShare of time at each level (current thresholds):")
print(levels.value_counts(normalize=True).round(3))
print("\nMean spread by year:")
print(df["spread"].groupby(df.index.year).mean().round(3))
print("\nBreach rate by level:")
print(df.groupby(levels, observed=True)["breach_next"].agg(["mean", "count"]).round(3))