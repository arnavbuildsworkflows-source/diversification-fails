import pytest
from pypdf import PdfReader

from riskcore.report import Finding, Scorecard, TestResult, render_memo


def card():
    return Scorecard("normal", [TestResult("kupiec", 7.83, 0.005, 0.05, "fail")], "fail")


def finding(text="Fat tails."):
    return Finding("Kupiec", "LR 7.83", "fail", text, "Use Student-t <v2> & retest.")


def text_of(path):
    reader = PdfReader(path)
    return len(reader.pages), " ".join(page.extract_text() for page in reader.pages)


@pytest.mark.parametrize("repeat", [1, 60])
def test_two_pages_with_all_parts(tmp_path, repeat):
    path = render_memo("Title", [card()], [finding("Fat tails. " * repeat)],
                       {"Method": "Rolling window."}, tmp_path / "m.pdf")
    pages, text = text_of(path)
    assert pages == 2
    for part in ("Kupiec", "LR 7.83", "fail", "Fat tails", "<v2> &", "project choices", "Rolling window"):
        assert part in text


def test_overflow_is_refused_not_truncated(tmp_path):
    with pytest.raises(ValueError, match="pages"):
        render_memo("T", [card()], [finding()], {"Method": "word " * 6000}, tmp_path / "m.pdf")


def test_finding_needs_every_part():
    with pytest.raises(ValueError):
        Finding("Kupiec", "", "fail", "cause", "fix")
