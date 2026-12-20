# from fastapi.testclient import TestClient

# from app.main import app

# client = TestClient(app)
# POS = {"RELIANCE.NS": 1000, "TCS.NS": 500}


# def test_health():
#     assert client.get("/health").status_code == 200


# def test_risk_returns_three_models():
#     r = client.post("/risk", json={"positions": POS, "confidence": 0.99})
#     assert r.status_code == 200
#     assert set(r.json()["var"]) == {"historical", "parametric", "monte_carlo"}


# def test_unknown_ticker_gives_422():
#     r = client.post("/risk", json={"positions": {"FAKE.NS": 10}})
#     assert r.status_code == 422


from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
POS = {"RELIANCE.NS": 1000, "TCS.NS": 500}


def test_health():
    assert client.get("/health").status_code == 200


def test_risk_returns_three_models():
    r = client.post("/risk", json={"positions": POS, "confidence": 0.99})
    assert r.status_code == 200
    assert set(r.json()["var"]) == {"historical", "parametric", "monte_carlo"}


def test_unknown_ticker_gives_422():
    r = client.post("/risk", json={"positions": {"FAKE.NS": 10}})
    assert r.status_code == 422


def test_overview_has_backtest_and_state():
    r = client.post("/api/overview", json={"positions": POS, "confidence": 0.99})
    assert r.status_code == 200
    body = r.json()
    assert body["state"]["label"] in {"CALM", "STRESSED", "CRISIS"}
    assert len(body["backtest"]["dates"]) == len(body["backtest"]["pnl"])

def test_attribution_and_whatif():
    r = client.post("/api/attribution", json={"positions": POS, "confidence": 0.99})
    assert r.status_code == 200
    assert abs(sum(x["var_share_pct"] for x in r.json()["rows"]) - 100) < 1e-6
    w = client.post("/api/whatif", json={"positions": POS, "ticker": "INFY.NS", "shares": 100})
    assert w.status_code == 200 and "delta_var" in w.json()
    bad = client.post("/api/whatif", json={"positions": POS, "ticker": "TCS.NS", "shares": -5000})
    assert bad.status_code == 422

def test_attribution_and_whatif():
    r = client.post("/api/attribution", json={"positions": POS, "confidence": 0.99})
    assert r.status_code == 200
    assert abs(sum(x["var_share_pct"] for x in r.json()["rows"]) - 100) < 1e-6
    w = client.post("/api/whatif", json={"positions": POS, "ticker": "INFY.NS", "shares": 100})
    assert w.status_code == 200 and "delta_var" in w.json()
    bad = client.post("/api/whatif", json={"positions": POS, "ticker": "TCS.NS", "shares": -5000})
    assert bad.status_code == 422


def test_varwalk_effects_add_up():
    r = client.post("/api/varwalk", json={"positions": POS, "confidence": 0.99, "days_back": 5})
    assert r.status_code == 200
    d = r.json()
    assert abs(sum(d["effects"].values()) - d["delta"]) < 1e-6
    bad = client.post("/api/varwalk", json={"positions": POS, "end": "not-a-date"})
    assert bad.status_code == 422

def test_replay_scenarios_and_errors():
    r = client.get("/api/replay/scenarios")
    assert r.status_code == 200 and len(r.json()["scenarios"]) >= 2
    bad = client.post("/api/replay", json={"positions": POS, "scenario": "nope"})
    assert bad.status_code == 422