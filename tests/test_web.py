import requests

from hoax_detector import web


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


def results(*links):
    return {"organic": [{"title": f"t{i}", "link": link, "snippet": "s"} for i, link in enumerate(links)]}


def test_reputable_domains_match_whole_hosts():
    assert web.is_reputable("https://www.reuters.com/world/x")
    assert web.is_reputable("https://feeds.bbc.co.uk/news")
    assert not web.is_reputable("https://reuters.com.example.net/fake")
    assert not web.is_reputable("https://notbbc.com/")
    assert not web.is_reputable("not a url")


def test_no_key_skips_the_search(monkeypatch):
    monkeypatch.setattr(web.requests, "post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("searched")))
    result = web.verify_claim("Anything.", "")
    assert result.sources_found == 0 and result.credibility_boost == 0 and "SERPER_API_KEY" in result.note


def test_search_counts_reputable_sources(monkeypatch):
    sent = {}

    def fake_post(url, headers, json, timeout):
        sent.update(url=url, headers=headers, json=json)
        return FakeResponse(results("https://apnews.com/a", "https://www.nature.com/b", "https://blog.example/c"))

    monkeypatch.setattr(web.requests, "post", fake_post)
    result = web.verify_claim("Water boils at 100 degrees. More text here.", "key123")
    assert sent["json"] == {"q": "Water boils at 100 degrees.", "num": 5}
    assert sent["headers"] == {"X-API-KEY": "key123"}
    assert (result.sources_found, result.reputable_sources, result.credibility_boost) == (3, 2, 15)


def test_boost_levels():
    def made(*reputable):
        return web.WebResult(sources=[{"is_reputable": r} for r in reputable])

    assert made(True, True, True).credibility_boost == 20
    assert made(True).credibility_boost == 10
    assert made(False, False, False).credibility_boost == 5
    assert made(False).credibility_boost == 0


def test_search_errors_count_as_no_sources(monkeypatch):
    monkeypatch.setattr(web.requests, "post", lambda *a, **k: FakeResponse({}, status=403))
    result = web.verify_claim("Claim.", "bad-key")
    assert result.sources_found == 0 and "failed" in result.note
