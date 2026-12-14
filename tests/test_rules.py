from hoax_detector.rules import START_SCORE, check_rules

PLAIN_NEWS = (
    "The Senate passed the budget bill on Thursday after a long debate, according to a statement from the committee."
)


def test_plain_news_keeps_its_score():
    result = check_rules(PLAIN_NEWS)
    assert result.flags == []
    assert result.score == START_SCORE


def test_words_are_matched_whole():
    # "all" inside "call", "small" and "overall" isn't extreme language, and "cure" inside "secure" isn't clickbait.
    result = check_rules(
        "Officials will call a small meeting about the overall plan to secure the data, a source said."
    )
    assert result.flags == []


def test_consensus_myth():
    result = check_rules("Sun orbits the Earth")
    assert "Contradicts established scientific consensus" in result.flags
    assert result.score == START_SCORE - 40 - 10  # also has no sources


def test_clickbait_emotional_and_formatting():
    text = "SHOCKING!!!! You won't believe this miracle cure doctors hate. Absolutely everyone is totally stunned!"
    result = check_rules(text)
    flags = " | ".join(result.flags)
    assert "A lot of clickbait language" in flags
    assert "emotional language" in flags
    assert "Many exclamation marks" in flags
    assert "No sources or citations mentioned" in flags
    assert result.score < 50


def test_capital_letters_and_percentages():
    assert "A lot of capital letters" in check_rules("THE GOVERNMENT IS HIDING THIS, a report says").flags
    assert "Large percentage claim" in check_rules("Prices rose 45 % last year, the data shows").flags


def test_score_never_goes_below_zero():
    text = "SUN ORBITS THE EARTH!!!! SHOCKING SECRET EXPOSED, LEAKED BY INSIDERS: 99% ALWAYS NEVER TOTALLY " * 3
    assert check_rules(text).score == 0


def test_empty_text():
    assert check_rules("").flags == ["No sources or citations mentioned"]
    assert check_rules(None).score == START_SCORE - 10
