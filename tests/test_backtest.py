import pytest

from app.risk.backtest import kupiec_test, basel_zone, christoffersen_independence

import pandas as pd


def test_kupiec_accepts_expected_breach_rate():
    # 1% breach rate over 1000 days = 10 breaches -> should not be rejected
    assert kupiec_test(10, 1000, 0.99)["reject_model"] is False


def test_kupiec_rejects_too_many_breaches():
    assert kupiec_test(30, 1000, 0.99)["reject_model"] is True


def test_basel_zones():
    assert basel_zone(4) == "green"
    assert basel_zone(7) == "yellow"
    assert basel_zone(10) == "red"

def test_christoffersen_rejects_clustered_breaches():
    h = pd.Series([False] * 500 + [True] * 10 + [False] * 490)
    assert christoffersen_independence(h)["reject_independence"] is True


def test_christoffersen_accepts_spread_out_breaches():
    h = pd.Series([i % 100 == 0 for i in range(1000)])
    assert christoffersen_independence(h)["reject_independence"] is False