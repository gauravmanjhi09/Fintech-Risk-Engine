# """FastAPI app exposing the risk engine."""
# from fastapi import FastAPI, HTTPException
# from pydantic import BaseModel, Field

# from app.data.loader import load_prices
# from app.models.portfolio import Portfolio
# from app.risk.var import (historical_var, parametric_var,
#                           monte_carlo_var, expected_shortfall)

# app = FastAPI(title="Risk Engine")
# PRICES = load_prices()  # loaded once at startup, from the cache


# class PortfolioRequest(BaseModel):
#     positions: dict[str, float] = Field(..., min_length=1)
#     confidence: float = Field(0.99, gt=0.5, lt=1)


# def build_portfolio(positions: dict) -> Portfolio:
#     try:
#         return Portfolio(positions, PRICES)
#     except ValueError as e:
#         raise HTTPException(status_code=422, detail=str(e))


# @app.get("/health")
# def health():
#     return {"status": "ok", "days_of_data": len(PRICES)}


# @app.post("/portfolio")
# def portfolio_summary(req: PortfolioRequest):
#     pf = build_portfolio(req.positions)
#     return {"total_value": pf.value,
#             "positions": pf.summary().reset_index(names="ticker").to_dict("records")}


# @app.post("/risk")
# def risk(req: PortfolioRequest):
#     pf = build_portfolio(req.positions)
#     pnl = pf.pnl_history()
#     c = req.confidence
#     return {
#         "confidence": c,
#         "portfolio_value": pf.value,
#         "var": {
#             "historical": historical_var(pnl, c),
#             "parametric": parametric_var(pnl, c),
#             "monte_carlo": monte_carlo_var(pf.asset_returns(), pf.position_values, c),
#         },
#         "expected_shortfall": expected_shortfall(pnl, c),
#     }


"""FastAPI app exposing the risk engine and serving the website."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.data.loader import load_prices, NIFTY_TICKERS
from app.models.portfolio import Portfolio

from app.risk.var import (historical_var, parametric_var, monte_carlo_var,
                          expected_shortfall, garch_var, t_monte_carlo_var)
from app.risk.backtest import (rolling_var, count_breaches, kupiec_test,
                               basel_zone, christoffersen_independence)
from app.risk.model_risk import model_risk_score

from app.risk.attribution import (component_var_parametric,
                                  component_es_historical, what_if_trade)

from functools import lru_cache

from app.risk.regime import fit_hmm, filter_regimes, REGIMES

from app.risk.varwalk import var_walk

app = FastAPI(title="Risk Engine")
PRICES = load_prices()  # loaded once at startup, from the cache
WEB_DIR = Path(__file__).resolve().parent.parent / "web"


class PortfolioRequest(BaseModel):
    positions: dict[str, float] = Field(..., min_length=1)
    confidence: float = Field(0.99, gt=0.5, lt=1)


def build_portfolio(positions: dict) -> Portfolio:
    try:
        return Portfolio(positions, PRICES)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@lru_cache(maxsize=1)
def regime_state():
    """Fit the HMM once on Nifty returns and cache it. Labels come from the
    forward filter, so each day's regime uses only data up to that day."""
    nifty = PRICES["^NSEI"].pct_change().dropna()
    r = nifty.values * 100
    probs = filter_regimes(fit_hmm(r), r)
    return nifty.index, r, probs, probs.argmax(axis=1)


regime_state()  # warm the cache at startup (takes a few seconds)


def volatility_state(pnl=None):
    """Current market regime from the HMM (CALM / STRESSED / CRISIS)."""
    idx, _, probs, labels = regime_state()
    return {"label": REGIMES[int(labels[-1])],
            "confidence": round(float(probs[-1].max()), 2),
            "as_of": idx[-1].strftime("%Y-%m-%d")}


@app.get("/health")
def health():
    return {"status": "ok", "days_of_data": len(PRICES)}


@app.post("/portfolio")
def portfolio_summary(req: PortfolioRequest):
    pf = build_portfolio(req.positions)
    return {"total_value": pf.value,
            "positions": pf.summary().reset_index(names="ticker").to_dict("records")}


@app.post("/risk")
def risk(req: PortfolioRequest):
    pf = build_portfolio(req.positions)
    pnl = pf.pnl_history()
    c = req.confidence
    return {
        "confidence": c,
        "portfolio_value": pf.value,
        "var": {
            "historical": historical_var(pnl, c),
            "parametric": parametric_var(pnl, c),
            "monte_carlo": monte_carlo_var(pf.asset_returns(), pf.position_values, c),
        },
        "expected_shortfall": expected_shortfall(pnl, c),
    }


@app.get("/api/tickers")
def tickers():
    return {"tickers": NIFTY_TICKERS}


@app.post("/api/overview")
def overview(req: PortfolioRequest):
    pf = build_portfolio(req.positions)
    pnl = pf.pnl_history()
    c = req.confidence
    rets = pf.asset_returns()
    values = pf.position_values

    # Headline numbers: full history
    var_models = {
        "historical": historical_var(pnl, c),
        "parametric": parametric_var(pnl, c),
        "monte_carlo": monte_carlo_var(rets, values, c),
        "monte_carlo_t": t_monte_carlo_var(rets, values, c),
        "garch": garch_var(pnl, pf.value, c),
    }
    es = expected_shortfall(pnl, c)

    # Model-risk panel: last 500 days, same basis as the validation study
    r_pnl, r_rets = pnl.iloc[-500:], rets.iloc[-500:]
    var_recent = {
        "historical": historical_var(r_pnl, c),
        "parametric": parametric_var(r_pnl, c),
        "monte_carlo": monte_carlo_var(r_rets, values, c),
        "monte_carlo_t": t_monte_carlo_var(r_rets, values, c),
        "garch": garch_var(r_pnl, pf.value, c),
    }
    mrisk = model_risk_score(var_recent)

    var_series = rolling_var(pnl, "historical", c, window=500)
    breaches = count_breaches(pnl, var_series)
    actual = pnl.loc[var_series.index]
    last250 = int(breaches.iloc[-250:].sum())

    return {
        "value": pf.value,
        "confidence": c,
        "var": var_models,
        "var_recent": var_recent,
        "expected_shortfall": es,
        "model_risk": mrisk,
        "state": volatility_state(pnl),
        "positions": pf.summary().reset_index(names="ticker").to_dict("records"),
        "backtest": {
            "dates": [d.strftime("%Y-%m-%d") for d in actual.index],
            "pnl": actual.round(0).tolist(),
            "neg_var": (-var_series).round(0).tolist(),
            "breach_dates": [d.strftime("%Y-%m-%d") for d in actual.index[breaches.values]],
            "breach_pnl": actual[breaches.values].round(0).tolist(),
            "kupiec": kupiec_test(int(breaches.sum()), len(breaches), c),
            "christoffersen": christoffersen_independence(breaches),
            "last250": last250,
            "basel_zone": basel_zone(last250),
        },
    }


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(WEB_DIR / "index.html")

class WhatIfRequest(PortfolioRequest):
    ticker: str
    shares: float


@app.post("/api/attribution")
def attribution(req: PortfolioRequest):
    pf = build_portfolio(req.positions)
    c = req.confidence
    rets, values = pf.asset_returns(), pf.position_values
    cv, total_var = component_var_parametric(rets, values, c)
    ce, total_es = component_es_historical(rets, values, c)
    rows = [{
        "ticker": t,
        "weight_pct": float(values[t] / values.sum() * 100),
        "var_share_pct": float(cv[t] / cv.sum() * 100),
        "es_share_pct": float(ce[t] / ce.sum() * 100),
        "component_var": float(cv[t]),
        "component_es": float(ce[t]),
    } for t in values.index]
    rows.sort(key=lambda r: r["var_share_pct"], reverse=True)
    return {"confidence": c, "total_var_parametric": total_var,
            "total_es_historical": total_es, "rows": rows}


@app.post("/api/whatif")
def whatif(req: WhatIfRequest):
    try:
        return what_if_trade(req.positions, req.ticker, req.shares, PRICES, req.confidence)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

class WalkRequest(PortfolioRequest):
    days_back: int = Field(1, ge=1, le=252)
    end: str | None = None


@app.post("/api/varwalk")
def varwalk(req: WalkRequest):
    try:
        return var_walk(PRICES, req.positions, req.confidence, req.days_back, end=req.end)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))