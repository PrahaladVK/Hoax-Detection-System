import pandas as pd
import pytest

from hoax_detector import HoaxDetector
from hoax_detector.report import COLUMNS, analyze_all, read_claims, to_markdown


@pytest.fixture
def detector():
    return HoaxDetector(serper_api_key="", use_sentiment_model=False)


def test_markdown_report(detector):
    text = "Sun orbits the Earth"
    report = to_markdown(text, detector.analyze(text))
    assert "**Credibility score:** 40/100" in report
    assert "- Contradicts established scientific consensus" in report
    assert "SERPER_API_KEY" in report


def test_batch_table_keeps_going_after_an_error(detector, monkeypatch):
    real_analyze = detector.analyze

    def flaky(text):
        if text == "boom":
            raise RuntimeError("bad input")
        return real_analyze(text)

    monkeypatch.setattr(detector, "analyze", flaky)
    table = analyze_all(detector, ["Sun orbits the Earth", "boom"])
    assert list(table.columns) == COLUMNS
    assert table.loc[0, "final_score"] == 40
    assert table.loc[1, "verdict"] == "Error: bad input"


def test_read_claims(tmp_path):
    txt = tmp_path / "claims.txt"
    txt.write_text("first claim\n\n  second claim  \n", encoding="utf-8")
    assert read_claims(txt) == ["first claim", "second claim"]

    csv = tmp_path / "claims.csv"
    pd.DataFrame({"claim": ["a", None, " b "], "other": [1, 2, 3]}).to_csv(csv, index=False)
    assert read_claims(csv) == ["a", "b"]

    with pytest.raises(ValueError, match="Unsupported"):
        read_claims(tmp_path / "claims.pdf")
