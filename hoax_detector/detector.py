"""Combines the rules, writing quality and web search into one credibility score."""

import logging
import os
import re
from dataclasses import dataclass
from functools import lru_cache

from textblob import TextBlob

from .rules import check_rules
from .web import WebResult, verify_claim
from .writing import WritingQuality, analyze_writing

log = logging.getLogger(__name__)

SENTIMENT_MODEL = "distilbert-base-uncased-finetuned-sst-2-english"

# Score at or above each threshold, highest first.
VERDICTS = [
    (80, "LIKELY CREDIBLE"),
    (60, "QUESTIONABLE - VERIFY FURTHER"),
    (40, "LIKELY MISLEADING"),
    (0, "LIKELY FAKE NEWS"),
]


@dataclass
class Analysis:
    final_score: int
    verdict: str
    rule_score: int
    rule_flags: list
    writing: WritingQuality
    sentiment: dict
    web: WebResult


def verdict_for(score):
    return next(label for threshold, label in VERDICTS if score >= threshold)


def writing_adjustment(writing):
    adjustment = 0
    if writing.spelling_score < 70:
        adjustment -= 10
    if writing.subjectivity > 0.7:
        adjustment -= 10
    return adjustment


@lru_cache(maxsize=1)
def _sentiment_model():
    """The transformer sentiment model, or None if transformers isn't installed."""
    try:
        from transformers import pipeline
    except ImportError:
        return None
    try:
        return pipeline("sentiment-analysis", model=SENTIMENT_MODEL)
    except Exception as error:  # a download or model error shouldn't stop the analysis
        log.warning("Couldn't load the sentiment model, using TextBlob instead: %s", error)
        return None


def analyze_sentiment(text, use_model=True):
    """Positive or negative tone. It's shown in the report but doesn't change the score."""
    text = (text or "")[:512]
    if not text.strip():
        return {"label": "NEUTRAL", "score": 0.5}
    model = _sentiment_model() if use_model else None
    if model is not None:
        result = model(text)[0]
        return {"label": result["label"], "score": float(result["score"])}
    polarity = TextBlob(text).sentiment.polarity
    if polarity > 0.1:
        return {"label": "POSITIVE", "score": (polarity + 1) / 2}
    if polarity < -0.1:
        return {"label": "NEGATIVE", "score": (1 - polarity) / 2}
    return {"label": "NEUTRAL", "score": 0.5}


class HoaxDetector:
    def __init__(self, serper_api_key=None, use_sentiment_model=True, strict=True):
        self.serper_api_key = serper_api_key if serper_api_key is not None else os.environ.get("SERPER_API_KEY")
        self.use_sentiment_model = use_sentiment_model
        # In strict mode, text that mentions a study or journal can't score above
        # "questionable" unless the web search found sources for it.
        self.strict = strict

    def analyze(self, text):
        text = text or ""
        rules = check_rules(text)
        writing = analyze_writing(text)
        web = verify_claim(text, self.serper_api_key)

        score = max(0, min(100, rules.score + writing_adjustment(writing) + web.credibility_boost))
        if self.strict and re.search(r"\b(?:study|journal)\b", text, re.IGNORECASE) and web.sources_found == 0:
            score = min(score, 60)

        return Analysis(
            final_score=score,
            verdict=verdict_for(score),
            rule_score=rules.score,
            rule_flags=rules.flags,
            writing=writing,
            sentiment=analyze_sentiment(text, self.use_sentiment_model),
            web=web,
        )
