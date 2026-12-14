"""Looks the claim up with the Serper Google Search API and counts reputable sources."""

import logging
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import requests
from textblob import TextBlob

log = logging.getLogger(__name__)

SEARCH_URL = "https://google.serper.dev/search"
RESULTS = 5
TIMEOUT_SECONDS = 10

REPUTABLE_DOMAINS = {
    "reuters.com",
    "apnews.com",
    "bbc.com",
    "bbc.co.uk",
    "cnn.com",
    "nytimes.com",
    "washingtonpost.com",
    "theguardian.com",
    "npr.org",
    "bloomberg.com",
    "forbes.com",
    "wsj.com",
    "aljazeera.com",
    "scientificamerican.com",
    "nature.com",
    "science.org",
}


@dataclass
class WebResult:
    sources: list = field(default_factory=list)  # dicts with title, url, snippet, is_reputable
    note: str = ""

    @property
    def sources_found(self):
        return len(self.sources)

    @property
    def reputable_sources(self):
        return sum(source["is_reputable"] for source in self.sources)

    @property
    def credibility_boost(self):
        reputable = self.reputable_sources
        if reputable >= 3:
            return 20
        if reputable == 2:
            return 15
        if reputable == 1:
            return 10
        return 5 if self.sources_found >= 3 else 0


def is_reputable(url):
    """True if the URL's host is a reputable domain or one of its subdomains."""
    host = (urlsplit(url).hostname or "").lower()
    return any(host == domain or host.endswith("." + domain) for domain in REPUTABLE_DOMAINS)


def search_query(text):
    """The first sentence, which is usually the claim itself."""
    sentences = TextBlob(text or "").sentences
    return str(sentences[0]) if sentences else (text or "")[:100]


def verify_claim(text, api_key):
    if not api_key:
        return WebResult(note="Web verification is off (SERPER_API_KEY isn't set).")
    try:
        response = requests.post(
            SEARCH_URL,
            headers={"X-API-KEY": api_key},
            json={"q": search_query(text), "num": RESULTS},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        results = response.json().get("organic", [])
    except (requests.RequestException, ValueError) as error:
        log.warning("Web search failed: %s", error)
        return WebResult(note="The web search failed, so it wasn't counted.")

    sources = [
        {
            "title": result.get("title", ""),
            "url": result.get("link", ""),
            "snippet": result.get("snippet", ""),
            "is_reputable": is_reputable(result.get("link", "")),
        }
        for result in results[:RESULTS]
    ]
    return WebResult(sources=sources)
