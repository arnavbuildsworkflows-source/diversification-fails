from riskcore.report import Rating, TestResult


def rate(tests: list[TestResult]) -> Rating:
    """Any p < .01 fails; every test passing passes; anything else is watch."""
    verdicts = [t.verdict for t in tests]
    if "fail" in verdicts:
        return "fail"
    return "pass" if verdicts and all(v == "pass" for v in verdicts) else "watch"
