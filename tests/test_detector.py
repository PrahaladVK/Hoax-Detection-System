import pytest

from hoax_detector import HoaxDetector
from hoax_detector import detector as detector_module
from hoax_detector.web import WebResult


@pytest.fixture
def detector(monkeypatch):
    monkeypatch.delenv("SERPER_API_KEY", raising=False)
    return HoaxDetector(use_sentiment_model=False)


@pytest.mark.parametrize(
    ("score", "verdict"),
    [
        (100, "LIKELY CREDIBLE"),
        (80, "LIKELY CREDIBLE"),
        (79, "QUESTIONABLE - VERIFY FURTHER"),
        (40, "LIKELY MISLEADING"),
        (39, "LIKELY FAKE NEWS"),
        (0, "LIKELY FAKE NEWS"),
    ],
)
def test_verdicts(score, verdict):
    assert detector_module.verdict_for(score) == verdict


def test_plain_news_is_credible(detector):
    analysis = detector.analyze("The Senate passed the budget bill on Thursday, according to a committee statement.")
    assert analysis.verdict == "LIKELY CREDIBLE"
    assert analysis.web.note  # explains that web search is off


def test_myth_scores_as_misleading(detector):
    analysis = detector.analyze("Sun orbits the Earth")
    assert analysis.final_score == 40 and analysis.verdict == "LIKELY MISLEADING"


def test_studies_need_sources_in_strict_mode(detector, monkeypatch):
    text = "A study in a medical journal found the treatment helped patients, researchers said."
    assert detector.analyze(text).final_score == 60
    assert HoaxDetector(serper_api_key="", use_sentiment_model=False, strict=False).analyze(text).final_score > 60

    found = WebResult(sources=[{"title": "", "url": "https://www.nature.com/x", "snippet": "", "is_reputable": True}])
    monkeypatch.setattr(detector_module, "verify_claim", lambda text, key: found)
    assert detector.analyze(text).final_score == 100


def test_sentiment_without_the_model():
    assert detector_module.analyze_sentiment("I love this wonderful day", use_model=False)["label"] == "POSITIVE"
    assert detector_module.analyze_sentiment("This is a terrible, awful mess", use_model=False)["label"] == "NEGATIVE"
    assert detector_module.analyze_sentiment("", use_model=False) == {"label": "NEUTRAL", "score": 0.5}
