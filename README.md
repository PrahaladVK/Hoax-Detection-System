# Hoax Detection System

Gives a piece of news text a credibility score from 0 to 100 and a verdict: likely credible, questionable, likely misleading or likely fake.

The score comes from three parts:

- Rules: points are taken off for clickbait phrases, extreme or emotional wording, large percentage claims, rumour wording, no mention of sources, lots of exclamation marks or capitals, and claims that contradict well-established science (such as a flat Earth).
- Writing: points are taken off for poor spelling or very subjective writing, measured with TextBlob.
- Web search (optional): the first sentence is searched with the [Serper](https://serper.dev) Google Search API, and points are added when reputable news or science sites come up.

The report also shows the text's sentiment from a DistilBERT model, but it doesn't change the score.

It's a heuristic tool, not a trained fake-news classifier. On 200 articles from the sample data (without web search), it judged 72% correctly, and it's easily fooled by fake stories written in a calm, news-like style. Run `python evaluate.py` to check it yourself.

## Running it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python -m textblob.download_corpora lite
python app.py
```

Then open http://localhost:7860. There are three tabs: check one text, check several (one per line), or upload a file. A .txt file has one claim per line; a .csv, .xlsx, .xls or .ods file has the claims in its first column. Batch results can be downloaded as CSV.

`python app.py --share` also creates a temporary public gradio.live link. Anyone with the link can use the app while it runs.

The first check downloads the sentiment model (about 260 MB). Without `torch` and `transformers` installed, TextBlob's sentiment is used instead.

To turn on web search, get a key from https://serper.dev and set it before starting the app, for example in PowerShell:

```
$env:SERPER_API_KEY = "your-key"
```

### In Google Colab

Open `HoaxDetectionSystem.ipynb` in Colab. It installs this repository and opens the app. Store the Serper key as a Colab secret named `SERPER_API_KEY`.

## Using it from Python

```python
from hoax_detector import HoaxDetector

analysis = HoaxDetector().analyze("Sun orbits the Earth")
print(analysis.final_score, analysis.verdict, analysis.rule_flags)
```

## Sample data

`sample_data/True.csv` and `sample_data/Fake.csv` are the [ISOT Fake News dataset](https://onlineacademiccommunity.uvic.ca/isot/2022/11/27/fake-news-detection-datasets/) from the University of Victoria: about 21,000 real Reuters articles and 23,000 fake ones, with title, text, subject and date. `evaluate.py` uses them to measure the detector.

## Files

- `hoax_detector/rules.py`: the keyword and formatting rules
- `hoax_detector/writing.py`: spelling, sentence length and subjectivity
- `hoax_detector/web.py`: the Serper search and the list of reputable sites
- `hoax_detector/detector.py`: combines the parts into a score and verdict
- `hoax_detector/report.py`: the Markdown report, the results table and reading batch files
- `app.py`: the Gradio web interface
- `evaluate.py`: scores a sample of the dataset
- `HoaxDetectionSystem.ipynb`: runs it in Google Colab
- `tests/`: tests, which run offline

## Checks

```
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
pytest
```

CI runs these on every push, plus `evaluate.py` on 200 articles.

## License

[MIT](LICENSE)
