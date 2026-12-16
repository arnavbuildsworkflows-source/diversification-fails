import pytest

from riskcore.report import Scorecard, TestResult


def result(verdict):
    return TestResult("kupiec", 1.0, 0.3, 0.05, verdict)


def test_pass_rating_accepted_when_every_test_passes():
    assert Scorecard("m", [result("pass")], "pass").rating == "pass"


@pytest.mark.parametrize("verdict", ["watch", "fail", "unavailable"])
def test_pass_rating_refused_otherwise(verdict):
    with pytest.raises(ValueError, match="pass"):
        Scorecard("m", [result("pass"), result(verdict)], "pass")


def test_pass_rating_refused_without_evidence():
    with pytest.raises(ValueError):
        Scorecard("m", [], "pass")


def test_unknown_verdict_refused():
    with pytest.raises(ValueError):
        result("ok")
