import pytest

from diversification_fails.ratings import rate
from riskcore.report import TestResult


def r(p):
    verdict = "unavailable" if p is None else "pass" if p >= 0.05 else "fail" if p < 0.01 else "watch"
    return TestResult("t", 0.0, p, 0.05, verdict)


@pytest.mark.parametrize(
    "a, b, expected",
    [(0.05, 0.05, "pass"), (0.01, 0.9, "watch"), (0.04, 0.02, "watch"), (0.9, 0.009, "fail"),
     (0.9, None, "watch"), (0.001, None, "fail")],
)
def test_rating_rules(a, b, expected):
    assert rate([r(a), r(b)]) == expected
