import pytest
from statsmodels.stats.proportion import proportions_ztest

from stats import analyze, days_needed, sample_size


def test_sample_size_textbook_value():
    assert sample_size(0.10, 0.02) == 3841


def test_days():
    assert days_needed(3841, 1000) == 8


def test_p_value_matches_statsmodels():
    r = analyze(5000, 500, 5000, 600, 0.02, 3841)
    assert r["p_value"] == pytest.approx(proportions_ztest([600, 500], [5000, 5000])[1])
    assert r["decision"] == "ship" and r["warning"] is None


def test_decisions():
    assert analyze(5000, 600, 5000, 500, 0.02, 3841)["decision"] == "don't ship"
    assert analyze(500, 50, 500, 55, 0.02, 3841)["decision"] == "inconclusive"


def test_uneven_split_gives_no_decision():
    assert analyze(5000, 500, 4000, 500, 0.02, 3841)["decision"] is None


def test_bad_input():
    with pytest.raises(ValueError):
        sample_size(0.99, 0.05)
    with pytest.raises(ValueError):
        analyze(100, 101, 100, 5, 0.02, 100)
