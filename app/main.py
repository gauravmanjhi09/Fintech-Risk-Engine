"""FastAPI app exposing the risk engine."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.data.loader import load_prices
from app.models.portfolio import Portfolio
from app.risk.var import (historical_var, parametric_var,
                          monte_carlo_var, expected_shortfall)

app = FastAPI(title="Risk Engine")
PRICES = load_prices()  # loaded once at startup, from the cache


class PortfolioRequest(BaseModel):
    positions: dict[str, float] = Field(..., min_length=1)
    confidence: float = Field(0.99, gt=0.5, lt=1)


def build_portfolio(positions: dict) -> Portfolio:
    try:
        return Portfolio(positions, PRICES)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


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