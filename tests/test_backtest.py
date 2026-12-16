import pytest

from app.risk.backtest import kupiec_test, basel_zone


def test_kupiec_accepts_expected_breach_rate():
    # 1% breach rate over 1000 days = 10 breaches -> should not be rejected
    assert kupiec_test(10, 1000, 0.99)["reject_model"] is False


def test_kupiec_rejects_too_many_breaches():
    assert kupiec_test(30, 1000, 0.99)["reject_model"] is True


def test_basel_zones():
    assert basel_zone(4) == "green"
    assert basel_zone(7) == "yellow"
    assert basel_zone(10) == "red"