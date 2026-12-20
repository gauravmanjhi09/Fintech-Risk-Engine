"""Historical replay: re-run the engine day by day through a past crisis,
using only the information that was available on each day."""
import warnings

import pandas as pd

from app.risk.var import (historical_var, parametric_var, monte_carlo_var,
                          t_monte_carlo_var, garch_var, expected_shortfall)
from app.risk.model_risk import model_risk_score
from app.risk.regime import fit_hmm, filter_regimes, REGIMES
from app.risk.varwalk import var_walk

SCENARIOS = {
    "covid": {"name": "COVID-19 crash", "start": "2020-02-03", "end": "2020-05-29",
              "blurb": "Global sell-off and the 23 March 2020 lockdown crash."},
    "demonetisation": {"name": "Demonetisation", "start": "2016-10-17", "end": "2017-01-31",
                       "blurb": "Currency notes withdrawn on 8 November 2016."},
    "election": {"name": "Election result day", "start": "2024-05-06", "end": "2024-07-05",
                 "blurb": "Sharp fall on 4 June 2024, when the results came out."},
}
WINDOW = 500        # days of history behind each day's VaR
MIN_HISTORY = 300   # days needed before the window starts (to fit the HMM)


def run_replay(prices: pd.DataFrame, positions: dict, start: str, end: str,
               confidence: float = 0.99, limit_multiple: float = 1.25,
               n_sims: int = 20_000, market: str = "^NSEI") -> dict:
    names = list(positions)
    missing = [n for n in names + [market] if n not in prices.columns]
    if missing:
        raise ValueError(f"No price data for: {missing}")

    q = pd.Series(positions, dtype=float)
    px = prices[names]
    rets = px.pct_change().dropna()
    idx = rets.index
    mkt = prices[market].pct_change().dropna().reindex(idx).values * 100

    s = int(idx.searchsorted(pd.Timestamp(start)))
    e = int(idx.searchsorted(pd.Timestamp(end), side="right"))
    if e <= s:
        raise ValueError("No trading days in that period")
    if s < MIN_HISTORY:
        raise ValueError(f"Need at least {MIN_HISTORY} days of history before {start}")

    frames, prev_var, cum = [], None, 0.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        # HMM fitted on data BEFORE the window; the filter only looks backwards
        probs = filter_regimes(fit_hmm(mkt[:s]), mkt[:e])
        for i in range(s, e):
            t = idx[i]
            hist = rets.iloc[max(0, i - WINDOW + 1): i + 1]
            values = q * px.loc[t]
            pnl_h = pd.Series(hist.values @ values.values)
            models = {
                "historical": historical_var(pnl_h, confidence),
                "parametric": parametric_var(pnl_h, confidence),
                "monte_carlo": monte_carlo_var(hist, values, confidence, n_sims=n_sims),
                "monte_carlo_t": t_monte_carlo_var(hist, values, confidence, n_sims=n_sims),
                "garch": garch_var(pnl_h, float(values.sum()), confidence),
            }
            mr = model_risk_score(models)
            realized = float((rets.iloc[i] * (q * px.loc[idx[i - 1]])).sum())
            cum += realized
            try:
                w = var_walk(prices, positions, confidence, days_back=1, end=t)
                top = max(w["effects"], key=lambda k: abs(w["effects"][k]))
                walk = {"driver": top, "effect": w["effects"][top], "delta": w["delta"]}
            except ValueError:
                walk = None
            p = probs[i]
            frames.append({
                "date": t.strftime("%Y-%m-%d"),
                "value": float(values.sum()),
                "pnl": realized,
                "cum_pnl": cum,
                "regime": REGIMES[int(p.argmax())],
                "regime_probs": {r: float(p[j]) for j, r in enumerate(REGIMES)},
                "var": models,
                "es": expected_shortfall(pnl_h, confidence),
                "spread": mr["spread"], "score": mr["score"],
                "level": mr["level"], "outlier": mr["outlier"],
                # breach: today's loss beat the forecast made at yesterday's close
                "breach": bool(prev_var is not None and -realized > prev_var),
                "walk": walk,
            })
            prev_var = models["historical"]

    limit = limit_multiple * frames[0]["var"]["historical"]
    for f in frames:
        f["limit_breached"] = bool(f["var"]["historical"] > limit)

            # Confirmed regime: 3 identical labels in a row, using only past days (no look-ahead)
    confirmed = frames[0]["regime"]
    for k, f in enumerate(frames):
        last = [x["regime"] for x in frames[max(0, k - 2):k + 1]]
        if len(last) == 3 and len(set(last)) == 1:
            confirmed = last[0]
        f["regime_confirmed"] = confirmed

    events = []
    for k in range(1, len(frames)):
        f, g = frames[k], frames[k - 1]
        base = {"i": k, "date": f["date"]}
        if f["regime_confirmed"] != g["regime_confirmed"]:
            events.append({**base, "kind": "regime",
                           "from": g["regime_confirmed"], "to": f["regime_confirmed"]})
        if f["level"] == "HIGH" and g["level"] != "HIGH":
            events.append({**base, "kind": "disagreement"})
        if f["breach"]:
            events.append({**base, "kind": "breach", "loss": -f["pnl"],
                           "forecast": g["var"]["historical"]})
        if f["limit_breached"] != g["limit_breached"]:
            events.append({**base, "kind": "limit", "over": f["limit_breached"]})

    worst = min(range(len(frames)), key=lambda k: frames[k]["pnl"])

        # Confirmed regime: 3 identical labels in a row, using only past days (no look-ahead)
    confirmed = frames[0]["regime"]
    for k, f in enumerate(frames):
        last = [x["regime"] for x in frames[max(0, k - 2):k + 1]]
        if len(last) == 3 and len(set(last)) == 1:
            confirmed = last[0]
        f["regime_confirmed"] = confirmed

    def mark(pred):
        for k, f in enumerate(frames):
            if pred(f):
                return {"i": k, "date": f["date"], "offset_days": k - worst}
        return None   # offset_days < 0 means it fired BEFORE the worst day

    summary = {
        "worst_day": {"i": worst, "date": frames[worst]["date"], "pnl": frames[worst]["pnl"]},
        "first_crisis": mark(lambda f: f["regime_confirmed"] == "CRISIS"),
        "first_crisis_raw": mark(lambda f: f["regime"] == "CRISIS"),
        "first_high_disagreement": mark(lambda f: f["level"] == "HIGH"),
        "first_limit_breach": mark(lambda f: f["limit_breached"]),
        "breaches": sum(f["breach"] for f in frames),
        "limit_breach_days": sum(f["limit_breached"] for f in frames),
        "crisis_days": sum(f["regime"] == "CRISIS" for f in frames),
    }
    return {
        "scenario": {"start": start, "end": end}, "confidence": confidence,
        "limit": limit, "limit_multiple": limit_multiple, "days": len(frames),
        "frames": frames, "events": events, "summary": summary,
        "assumptions": [
            "Hypothetical: today's share counts are held constant through the past.",
            f"HMM fitted only on data before {start}; not refitted during the window.",
            f"Desk limit = {limit_multiple} x the historical VaR on day 1 (illustrative).",
        ],
    }