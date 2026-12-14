"""Turning analyses into a Markdown report or a results table, and reading batch files."""

from pathlib import Path

import pandas as pd

COLUMNS = ["text", "final_score", "verdict", "rule_score", "subjectivity", "spelling", "reputable_sources"]
PREVIEW_CHARS = 800


def shorten(text, limit):
    text = text.strip()
    return text if len(text) <= limit else text[:limit] + "..."


def bullets(items):
    return "\n".join(f"- {item}" for item in items) if items else "- None"


def to_markdown(text, analysis):
    web = analysis.web
    sources = []
    for i, source in enumerate(web.sources[:3], 1):
        badge = " (reputable)" if source["is_reputable"] else ""
        sources.append(f"{i}. [{source['title'] or '(no title)'}]({source['url']}){badge}\n   {source['snippet']}")
    note = f"\n> {web.note}\n" if web.note else ""
    return f"""### Input
{shorten(text, PREVIEW_CHARS)}

---

### Result
- **Credibility score:** {analysis.final_score}/100
- **Verdict:** {analysis.verdict}

### Rules
- **Rule score:** {analysis.rule_score}/100

{bullets(analysis.rule_flags)}

### Writing
- **Sentiment:** {analysis.sentiment["label"]} ({analysis.sentiment["score"]:.2f})
- **Average sentence length:** {analysis.writing.avg_sentence_length:.1f} words
- **Spelling:** {analysis.writing.spelling_score:.1f}/100
- **Subjectivity:** {analysis.writing.subjectivity:.2f}

### Web search
- **Sources found:** {web.sources_found}
- **Reputable sources:** {web.reputable_sources}
- **Score added:** +{web.credibility_boost}
{note}
{chr(10).join(sources) if sources else "No sources."}
"""


def to_row(text, analysis):
    return {
        "text": shorten(text, 120),
        "final_score": analysis.final_score,
        "verdict": analysis.verdict,
        "rule_score": analysis.rule_score,
        "subjectivity": round(analysis.writing.subjectivity, 3),
        "spelling": round(analysis.writing.spelling_score, 1),
        "reputable_sources": analysis.web.reputable_sources,
    }


def analyze_all(detector, texts):
    """A results table with one row per text. A text that fails gets its error as the verdict."""
    rows = []
    for text in texts:
        try:
            rows.append(to_row(text, detector.analyze(text)))
        except Exception as error:  # one bad row shouldn't stop the batch
            rows.append({"text": shorten(text, 120), "verdict": f"Error: {error}"})
    return pd.DataFrame(rows, columns=COLUMNS)


def read_claims(path):
    """Claims from a file: one per line for .txt, the first column for .csv, .xlsx, .xls and .ods."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".txt":
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return [line.strip() for line in lines if line.strip()]
    if suffix == ".csv":
        table = pd.read_csv(path)
    elif suffix in (".xlsx", ".xls", ".ods"):
        table = pd.read_excel(path)
    else:
        raise ValueError("Unsupported file type. Use .txt, .csv, .xlsx, .xls or .ods.")
    if table.empty:
        return []
    return [claim.strip() for claim in table.iloc[:, 0].dropna().astype(str) if claim.strip()]
