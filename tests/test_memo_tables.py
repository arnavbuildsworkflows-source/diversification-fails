import pytest
from pypdf import PdfReader

from riskcore.report import Finding, Scorecard, TestResult, render_memo

CARD = Scorecard("m", [TestResult("t", 1.0, 0.5, 0.05, "pass")], "pass")


def pages(path):
    return [page.extract_text() for page in PdfReader(path).pages]


def test_table_sections_and_shared_explanations_are_printed_once(tmp_path):
    findings = [Finding(f"test{i}", f"{i} hits", "pass", "Same cause.", "Same fix.") for i in range(6)]
    sections = {"Calibration": [["bucket", "defaults"], ["1", "17"]], "Data": "text"}
    out = render_memo("T", [CARD], findings, sections, tmp_path / "m.pdf", compact=True)
    first, second = pages(out)
    assert "bucket" in first and "17" in first and "['" not in first
    assert second.count("Same cause.") == 1 and all(f"test{i}" in second for i in range(6))


def test_default_layout_is_unchanged(tmp_path):
    findings = [Finding(f"test{i}", "n", "pass", "Same cause.", "Same fix.") for i in range(3)]
    out = render_memo("T", [CARD], findings, {"Data": "text"}, tmp_path / "m.pdf")
    assert pages(out)[1].count("Same cause.") == 3


def test_ragged_table_is_refused(tmp_path):
    with pytest.raises(ValueError, match="table"):
        render_memo("T", [CARD], [], {"X": [["a", "b"], ["c"]]}, tmp_path / "m.pdf")


def test_page_two_sections_follow_the_findings(tmp_path):
    findings = [Finding("test", "n", "pass", "Cause.", "Fix.")]
    out = render_memo(
        "T", [CARD], findings, {"Data": "text"}, tmp_path / "m.pdf",
        page_two={"Definition": "90 days past due", "Calibration": [["bucket"], ["7"]]},
    )
    first, second = pages(out)
    assert "Definition" not in first
    assert second.index("Cause.") < second.index("Definition") < second.index("bucket")
