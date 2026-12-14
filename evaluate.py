"""Checks how well the detector separates the real and fake articles in sample_data.

Run it with: python evaluate.py [--per-file 200]

It counts an article as judged "real" when the verdict is LIKELY CREDIBLE. Web
search and the sentiment model are turned off, so the numbers only reflect the
rules and the writing checks.
"""

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd

from hoax_detector import HoaxDetector

DATA = Path(__file__).resolve().parent / "sample_data"


def load_sample(per_file, seed):
    articles = []
    for label, name in (("real", "True.csv"), ("fake", "Fake.csv")):
        table = pd.read_csv(DATA / name).sample(per_file, random_state=seed)
        articles += [(label, f"{row.title}. {row.text}") for row in table.itertuples()]
    return articles


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--per-file", type=int, default=200, help="articles to sample from each file")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    detector = HoaxDetector(serper_api_key="", use_sentiment_model=False)
    verdicts = {"real": Counter(), "fake": Counter()}
    correct = 0
    articles = load_sample(args.per_file, args.seed)
    for label, text in articles:
        verdict = detector.analyze(text).verdict
        verdicts[label][verdict] += 1
        correct += (verdict == "LIKELY CREDIBLE") == (label == "real")

    print(f"{correct} of {len(articles)} right ({100 * correct / len(articles):.0f}%)")
    for label, counts in verdicts.items():
        print(f"  {label} articles: " + ", ".join(f"{verdict} {n}" for verdict, n in counts.most_common()))


if __name__ == "__main__":
    main()
