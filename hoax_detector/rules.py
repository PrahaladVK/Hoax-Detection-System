"""Keyword and formatting rules that lower a text's credibility score."""

import re
from dataclasses import dataclass, field

START_SCORE = 90

CLICKBAIT = [
    "shocking",
    "unbelievable",
    "you won't believe",
    "secret",
    "exposed",
    "revealed",
    "doctors hate",
    "this one trick",
    "urgent",
    "must see",
    "must watch",
    "incredible",
    "miracle",
    "cure",
    "what happens next",
    "goes viral",
    "the truth about",
    "wake up",
    "share before",
    "they don't want you to know",
]

EXTREME = [
    "always",
    "never",
    "everyone",
    "nobody",
    "everywhere",
    "nowhere",
    "completely",
    "totally",
    "absolutely",
    "entirely",
    "guaranteed",
    "100%",
    "undeniable",
]

EMOTIONAL = [
    "outrage",
    "outrageous",
    "shocking",
    "devastating",
    "horrific",
    "amazing",
    "incredible",
    "unbelievable",
    "stunning",
    "mind-blowing",
    "miracle",
    "disgusting",
    "terrifying",
    "breakthrough",
    "revolutionary",
    "groundbreaking",
]

# Claims that contradict well-established science.
CONSENSUS_MYTHS = [
    r"\bsun\s+orbits\s+the\s+earth\b",
    r"\bearth\s+is\s+flat\b",
    r"\b5g\s+causes\s+covid\b",
    r"\bmoon\s+landing\s+(?:is|was)\s+(?:fake|a\s+hoax)\b",
    r"\bvaccines?\s+causes?\s+autism\b",
]

HEDGING = r"\b(?:reportedly|rumou?rs?|anonymous sources?|insiders?|leaked)\b"
SOURCING = r"\b(?:according to|sources?|study|studies|research|report(?:ed|s)?|journal|paper|data|doi)\b|https?://"
BIG_PERCENTAGE = r"\b\d{2,}(?:\.\d+)?\s?%"


def phrase_pattern(phrases):
    """One regex matching any of the phrases as whole words."""
    alternatives = "|".join(re.escape(phrase) for phrase in sorted(phrases, key=len, reverse=True))
    return re.compile(rf"(?<![\w-])(?:{alternatives})(?![\w-])", re.IGNORECASE)


CLICKBAIT_RE = phrase_pattern(CLICKBAIT)
EXTREME_RE = phrase_pattern(EXTREME)
EMOTIONAL_RE = phrase_pattern(EMOTIONAL)


@dataclass
class RuleResult:
    score: int = START_SCORE
    flags: list = field(default_factory=list)

    def penalize(self, points, flag):
        self.score -= points
        self.flags.append(flag)


def tiered_penalty(result, count, high_threshold, high_points, low_points, high_flag, low_flag):
    if count > high_threshold:
        result.penalize(high_points, f"{high_flag} ({count} found)")
    elif count > 0:
        result.penalize(low_points, f"{low_flag} ({count} found)")


def check_rules(text):
    """Scores the text from 0 to 100 and lists the rules it broke."""
    text = text or ""
    lower = text.lower()
    result = RuleResult()

    if any(re.search(pattern, lower) for pattern in CONSENSUS_MYTHS):
        result.penalize(40, "Contradicts established scientific consensus")

    tiered_penalty(
        result, len(CLICKBAIT_RE.findall(text)), 2, 20, 10, "A lot of clickbait language", "Some clickbait language"
    )
    tiered_penalty(
        result,
        len(EXTREME_RE.findall(text)),
        5,
        15,
        5,
        "A lot of extreme or absolute words",
        "Some extreme or absolute words",
    )
    tiered_penalty(
        result, len(EMOTIONAL_RE.findall(text)), 3, 15, 5, "Highly emotional language", "Some emotional language"
    )

    if re.search(BIG_PERCENTAGE, lower):
        result.penalize(10, "Large percentage claim")
    if re.search(HEDGING, lower):
        result.penalize(5, "Rumour or unattributed wording")
    if not re.search(SOURCING, lower):
        result.penalize(10, "No sources or citations mentioned")
    if text.count("!") > 3:
        result.penalize(10, "Many exclamation marks")

    letters = [c for c in text if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.15:
        result.penalize(10, "A lot of capital letters")

    result.score = max(0, min(100, result.score))
    return result
