import numpy as np
import pandas as pd
import pytest

from app.risk.replay import run_replay

POS = {"A": 100, "B": 50, "C": 80}


def make_prices(seed=3, n=800):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2018-01-01", periods=n, freq="B")
    vol = np.where(np.arange(n) > 400, 0.02, 0.008)       # volatility jumps halfway
    steps = 1 + rng.normal(0.0003, 1, (n, 4)) * vol[:, None]
    return pd.DataFrame(100 * steps.cumprod(axis=0), index=idx,
                        columns=["A", "B", "C", "^NSEI"])


def go(prices, a=390, b=404):
    return run_replay(prices, POS, str(prices.index[a].date()),
                      str(prices.index[b].date()), 0.99, n_sims=2000)


def test_frames_cover_the_window():
    p = make_prices()
    res = go(p)
    assert res["days"] == 15
    assert [f["date"] for f in res["frames"]] == [d.strftime("%Y-%m-%d") for d in p.index[390:405]]


def test_no_lookahead():
    p = make_prices()
    p2 = p.copy()
    p2.iloc[400:] = p2.iloc[400:] * 1.4        # change only the FUTURE (from day index 400)
    a, b = go(p), go(p2)
    for j in range(10):                         # frames for dates up to index 399
        fa, fb = a["frames"][j], b["frames"][j]
        assert fa["pnl"] == pytest.approx(fb["pnl"])
        assert fa["var"]["historical"] == pytest.approx(fb["var"]["historical"])
        assert fa["var"]["garch"] == pytest.approx(fb["var"]["garch"])
        assert fa["regime"] == fb["regime"]
        assert fa["spread"] == pytest.approx(fb["spread"])
    assert a["frames"][10]["pnl"] != pytest.approx(b["frames"][10]["pnl"])


def test_breach_flags_cumulative_pnl_and_limit():
    f = go(make_prices())["frames"]
    res = go(make_prices())
    assert f[0]["breach"] is False
    for k in range(1, len(f)):
        assert f[k]["breach"] == (-f[k]["pnl"] > f[k - 1]["var"]["historical"])
    assert f[-1]["cum_pnl"] == pytest.approx(sum(x["pnl"] for x in f))
    assert res["limit"] == pytest.approx(1.25 * f[0]["var"]["historical"])
    for x in f:
        assert x["limit_breached"] == (x["var"]["historical"] > res["limit"])


def test_summary_and_events_are_consistent():
    res = go(make_prices())
    f, s = res["frames"], res["summary"]
    assert s["worst_day"]["pnl"] == pytest.approx(min(x["pnl"] for x in f))
    assert s["breaches"] == sum(x["breach"] for x in f)
    ev = [e["i"] for e in res["events"]]
    assert ev == sorted(ev) and all(1 <= i < res["days"] for i in ev)


def test_bad_inputs_raise():
    p = make_prices()
    with pytest.raises(ValueError):
        run_replay(p, {"ZZZ": 5}, "2020-01-01", "2020-02-01")
    with pytest.raises(ValueError):          # too little history before the start
        run_replay(p, POS, str(p.index[100].date()), str(p.index[110].date()))
    with pytest.raises(ValueError):          # window is after the data ends
        run_replay(p, POS, "2030-01-01", "2030-02-01")

def test_confirmed_regime_needs_three_days_in_a_row():
    f = go(make_prices())["frames"]
    for k in range(2, len(f)):
        last3 = {x["regime"] for x in f[k - 2:k + 1]}
        if len(last3) == 1:
            assert f[k]["regime_confirmed"] == f[k]["regime"]
        if f[k]["regime_confirmed"] != f[k - 1]["regime_confirmed"]:
            assert len(last3) == 1