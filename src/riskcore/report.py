from dataclasses import astuple, dataclass
from pathlib import Path
from typing import Literal, get_args
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate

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


@dataclass(frozen=True)
class Finding:
    test: str
    number: str
    verdict: Verdict
    cause_or_limitation: str
    fix: str

    def __post_init__(self) -> None:
        if not all(astuple(self)):
            raise ValueError("a finding needs test, number, verdict, cause and fix")


def render_memo(
    title: str,
    scorecards: list[Scorecard],
    findings: list[Finding],
    sections: dict[str, str],
    path: Path,
) -> Path:
    """Page 1: summary and sections. Page 2: findings. Exactly two pages or an error."""
    styles = getSampleStyleSheet()

    def text(value: str, style: str = "BodyText") -> Paragraph:
        return Paragraph(escape(value), styles[style])

    story = [text(title, "Title")]
    for card in scorecards:
        story.append(text(f"{card.model}: {card.rating}"))
    for heading, body in sections.items():
        story += [text(heading, "Heading2"), text(body)]
    story += [PageBreak(), text("Findings", "Heading1")]
    for f in findings:
        story.append(text(f"{f.test}: {f.number}. Verdict: {f.verdict}", "Heading3"))
        story += [text(f"Cause or limitation: {f.cause_or_limitation}"), text(f"Fix: {f.fix}")]
    story.append(text("Rating thresholds are project choices, not regulatory limits."))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    document = SimpleDocTemplate(str(temporary), pagesize=letter, title=title, invariant=1)
    document.build(story)
    if document.page != 2:
        temporary.unlink()
        raise ValueError(f"memo came to {document.page} pages; it must be 2")
    temporary.replace(path)
    return path
