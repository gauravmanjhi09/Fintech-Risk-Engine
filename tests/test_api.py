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
    assert body["state"]["label"] in {"CALM", "ELEVATED", "STRESSED"}
    assert len(body["backtest"]["dates"]) == len(body["backtest"]["pnl"])