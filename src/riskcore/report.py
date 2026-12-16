from dataclasses import astuple, dataclass
from pathlib import Path
from typing import Literal, get_args
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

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
    sections: dict[str, str | list[list[str]]],
    path: Path,
    compact: bool = False,
    page_two: dict[str, str | list[list[str]]] | None = None,
) -> Path:
    """Page 1: summary and sections. Page 2: findings. Exactly two pages or an error.

    A list-of-rows section becomes a table (first row is the header). `compact` tabulates
    findings and prints each distinct cause and fix once. `page_two` sections follow them.
    """
    styles = getSampleStyleSheet()

    def text(value: str, style: str = "BodyText") -> Paragraph:
        return Paragraph(escape(value), styles[style])

    def table(rows: list[list[str]]) -> Table:
        if not rows or len({len(row) for row in rows}) != 1:
            raise ValueError("a table needs rows of equal length")
        small = ParagraphStyle("Cell", parent=styles["BodyText"], fontSize=8, leading=9.5, spaceBefore=0)
        cells = [[Paragraph(escape(str(cell)), small) for cell in row] for row in rows]
        style = [("GRID", (0, 0), (-1, -1), 0.25, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]
        return Table(cells, repeatRows=1, style=TableStyle(style))

    def blocks(content: dict) -> list:
        out = []
        for heading, body in content.items():
            out += [text(heading, "Heading2"), text(body) if isinstance(body, str) else table(body)]
        return out

    story = [text(title, "Title")]
    ratings = [f"{card.model}: {card.rating}" for card in scorecards]
    story += [text("; ".join(ratings))] if compact else [text(r) for r in ratings]
    story += blocks(sections)
    story += [PageBreak(), text("Findings", "Heading1")]
    if compact and findings:
        notes = list(dict.fromkeys((f.cause_or_limitation, f.fix) for f in findings))
        rows = [["Test", "Result", "Verdict", "Note"]]
        rows += [
            [f.test, f.number, f.verdict, str(notes.index((f.cause_or_limitation, f.fix)) + 1)]
            for f in findings
        ]
        story.append(table(rows))
        story += [
            text(f"Note {i}. Cause or limitation: {cause} Fix: {fix}")
            for i, (cause, fix) in enumerate(notes, 1)
        ]
    for f in [] if compact else findings:
        story.append(text(f"{f.test}: {f.number}. Verdict: {f.verdict}", "Heading4"))
        story.append(text(f"Cause or limitation: {f.cause_or_limitation} Fix: {f.fix}"))
    story += blocks(page_two or {})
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
