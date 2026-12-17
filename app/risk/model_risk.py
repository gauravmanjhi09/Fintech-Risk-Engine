"""Model risk: how much do the VaR models disagree?"""
import numpy as np

# Judgement thresholds on (max - min) / median. To be calibrated in the report.

# Calibrated on 500-day rolling windows, 2017-2026 (notebooks/validate_model_risk.py).
# HIGH is roughly the top quartile of observed spreads. In-sample, so treat as indicative.
LOW, HIGH = 0.20, 0.38


def model_risk_score(var_by_model: dict) -> dict:
    names = list(var_by_model)
    vals = np.array([var_by_model[n] for n in names], dtype=float)
    median = float(np.median(vals))
    spread = float((vals.max() - vals.min()) / median)
    level = "LOW" if spread < LOW else "MEDIUM" if spread < HIGH else "HIGH"
    outlier = names[int(np.argmax(np.abs(vals - median)))]
    return {"spread": spread, "score": int(min(100, round(spread / 0.4 * 100))),
            "level": level, "outlier": outlier, "median": median}