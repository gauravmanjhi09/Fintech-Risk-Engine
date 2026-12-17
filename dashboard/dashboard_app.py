"""Streamlit dashboard v1: portfolio, VaR comparison, backtest chart."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))  # so `app` imports work

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.data.loader import load_prices, NIFTY_TICKERS
from app.models.portfolio import Portfolio
from app.risk.var import (historical_var, parametric_var,
                          monte_carlo_var, expected_shortfall)
from app.risk.backtest import rolling_var, count_breaches, kupiec_test, basel_zone

st.set_page_config(page_title="Risk Engine", layout="wide")
st.title("Portfolio Risk Engine")


@st.cache_data
def get_prices():
    return load_prices()


prices = get_prices()

# ---- Sidebar: build the portfolio ----
st.sidebar.header("Portfolio")
default = {"RELIANCE.NS": 1000, "HDFCBANK.NS": 1500, "TCS.NS": 500,
           "INFY.NS": 1000, "SBIN.NS": 2000, "ITC.NS": 3000}
chosen = st.sidebar.multiselect("Stocks", NIFTY_TICKERS, default=list(default))
positions = {}
for t in chosen:
    positions[t] = st.sidebar.number_input(f"{t} shares", min_value=0,
                                           value=default.get(t, 100), step=100)
positions = {t: q for t, q in positions.items() if q > 0}
confidence = st.sidebar.selectbox("Confidence", [0.95, 0.99], index=1)

if not positions:
    st.info("Pick at least one stock with a non-zero quantity.")
    st.stop()

pf = Portfolio(positions, prices)
pnl = pf.pnl_history()

# ---- Top metrics ----
hist = historical_var(pnl, confidence)
param = parametric_var(pnl, confidence)
mc = monte_carlo_var(pf.asset_returns(), pf.position_values, confidence)
es = expected_shortfall(pnl, confidence)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Portfolio value", f"Rs {pf.value:,.0f}")
c2.metric(f"Historical VaR {confidence:.0%}", f"Rs {hist:,.0f}", f"{hist / pf.value:.2%} of value", delta_color="off")
c3.metric(f"Expected Shortfall {confidence:.0%}", f"Rs {es:,.0f}", f"{es / pf.value:.2%} of value", delta_color="off")
c4.metric("Model spread", f"{(max(hist, param, mc) - min(hist, param, mc)) / hist:.1%}",
          "max-min gap vs historical", delta_color="off")

# ---- Tabs ----
tab1, tab2, tab3 = st.tabs(["Portfolio", "VaR models", "Backtest"])

with tab1:
    st.dataframe(pf.summary(), use_container_width=True)
    pie = go.Figure(go.Pie(labels=pf.position_values.index, values=pf.position_values.values, hole=0.4))
    pie.update_layout(title="Allocation by value")
    st.plotly_chart(pie, use_container_width=True)

with tab2:
    comp = pd.DataFrame({"Method": ["Historical", "Parametric", "Monte Carlo"],
                         "VaR (Rs)": [hist, param, mc]})
    st.plotly_chart(go.Figure(go.Bar(x=comp["Method"], y=comp["VaR (Rs)"])).update_layout(
        title=f"{confidence:.0%} one-day VaR by method"), use_container_width=True)
    st.caption("When the models disagree, no single number should be trusted blindly.")
    fig = go.Figure(go.Histogram(x=pnl, nbinsx=80))
    fig.add_vline(x=-hist, line_color="red", annotation_text="-VaR")
    fig.update_layout(title="Distribution of historical daily P&L (Rs)")
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    var_series = rolling_var(pnl, "historical", confidence, window=500)
    breaches = count_breaches(pnl, var_series)
    actual = pnl.loc[var_series.index]
    res = kupiec_test(int(breaches.sum()), len(breaches), confidence)
    last250 = int(breaches.iloc[-250:].sum())

    b1, b2, b3 = st.columns(3)
    b1.metric("Breaches", f"{res['breaches']} (expected {res['expected']})")
    b2.metric("Kupiec p-value", res["p_value"], "model rejected" if res["reject_model"] else "model not rejected", delta_color="off")
    b3.metric("Basel zone (last 250d)", f"{basel_zone(last250)} ({last250})")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=actual.index, y=actual, mode="lines", name="Daily P&L",
                             line=dict(color="lightgray", width=1)))
    fig.add_trace(go.Scatter(x=var_series.index, y=-var_series, mode="lines", name="-VaR",
                             line=dict(color="navy")))
    fig.add_trace(go.Scatter(x=actual.index[breaches.values], y=actual[breaches.values],
                             mode="markers", name="Breaches", marker=dict(color="red", size=6)))
    fig.update_layout(title="Backtest: P&L vs VaR")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Basel zones are defined for 99% VaR; at 95% treat the zone as indicative only.")