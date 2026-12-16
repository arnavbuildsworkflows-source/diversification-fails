from dataclasses import dataclass
from typing import Literal, get_args

Verdict = Literal["pass", "watch", "fail", "unavailable"]
Rating = Literal["pass", "watch", "fail"]


@dataclass(frozen=True)
class TestResult:
    __test__ = False  # stops pytest collecting this class

    name: str
    statistic: float | None
    p_value: float | None
    threshold: float | str
    verdict: Verdict

    def __post_init__(self) -> None:
        if self.verdict not in get_args(Verdict):
            raise ValueError(f"unknown verdict: {self.verdict}")


@dataclass(frozen=True)
class Scorecard:
    model: str
    tests: list[TestResult]
    rating: Rating

    def __post_init__(self) -> None:
        if self.rating not in get_args(Rating):
            raise ValueError(f"unknown rating: {self.rating}")
        clean = bool(self.tests) and all(t.verdict == "pass" for t in self.tests)
        if self.rating == "pass" and not clean:
            raise ValueError("a pass rating needs every test to pass")
