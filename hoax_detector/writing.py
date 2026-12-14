"""Writing-quality measures: sentence length, spelling and subjectivity."""

from dataclasses import dataclass

from textblob import TextBlob
from textblob.en import spelling

SUFFIXES = ("ing", "ies", "ied", "ed", "es", "s", "ly", "er", "est")
MAX_WORDS_CHECKED = 250


@dataclass
class WritingQuality:
    avg_sentence_length: float
    spelling_score: float  # percentage of words that are spelled correctly
    subjectivity: float  # 0 is objective, 1 is very subjective


def is_known_word(word):
    """True if the word, or the word without a common suffix, is in TextBlob's dictionary."""
    word = word.lower()
    if word in spelling:
        return True
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) > len(suffix) + 2:
            stem = word[: -len(suffix)]
            if stem in spelling or stem + "e" in spelling or (suffix in ("ies", "ied") and stem + "y" in spelling):
                return True
    return False


def spelling_score(words):
    """Share of lowercase words that are known. Capitalised words are skipped,
    since names and places often aren't in the dictionary."""
    checked = [w for w in words[:MAX_WORDS_CHECKED] if w.isalpha() and w.islower()]
    if not checked:
        return 100.0
    known = sum(is_known_word(w) for w in checked)
    return 100.0 * known / len(checked)


def analyze_writing(text):
    blob = TextBlob(text or "")
    words, sentences = blob.words, blob.sentences
    return WritingQuality(
        avg_sentence_length=len(words) / len(sentences) if sentences else 0.0,
        spelling_score=spelling_score(list(words)),
        subjectivity=blob.sentiment.subjectivity,
    )
