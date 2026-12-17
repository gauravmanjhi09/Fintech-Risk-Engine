from app.risk.model_risk import model_risk_score


def test_low_when_models_agree():
    assert model_risk_score({"a": 100, "b": 102, "c": 101})["level"] == "LOW"


def test_high_when_one_model_is_far_off():
    r = model_risk_score({"a": 100, "b": 100, "c": 200})
    assert r["level"] == "HIGH" and r["outlier"] == "c"