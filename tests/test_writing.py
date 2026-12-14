from hoax_detector.writing import analyze_writing, is_known_word, spelling_score


def test_known_words_include_common_inflections():
    for word in ["orbits", "studies", "reported", "running", "quickly", "the"]:
        assert is_known_word(word), word
    for word in ["recieve", "goverment", "xqzt"]:
        assert not is_known_word(word), word


def test_names_are_skipped():
    assert spelling_score(["Sun", "orbits", "the", "Earth"]) == 100.0
    assert spelling_score(["the", "goverment", "said", "it"]) == 75.0
    assert spelling_score([]) == 100.0


def test_analyze_writing():
    writing = analyze_writing("This is great. I absolutely love it!")
    assert writing.avg_sentence_length == 3.5
    assert writing.spelling_score == 100.0
    assert 0.5 < writing.subjectivity <= 1
    assert analyze_writing("").avg_sentence_length == 0
