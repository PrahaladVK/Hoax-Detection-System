"""Web interface for the hoax detector. Run it with: python app.py [--share]"""

import argparse
import tempfile

import gradio as gr

from hoax_detector import HoaxDetector
from hoax_detector.report import COLUMNS, analyze_all, read_claims, to_markdown

detector = HoaxDetector()


def results_file(table):
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".csv", encoding="utf-8", newline="") as f:
        table.to_csv(f, index=False)
        return f.name


def check_one(text):
    if not text or not text.strip():
        return "Paste a headline or paragraph first."
    return to_markdown(text, detector.analyze(text))


def check_lines(text):
    claims = [line.strip() for line in (text or "").splitlines() if line.strip()]
    table = analyze_all(detector, claims)
    return table, results_file(table)


def check_file(path):
    try:
        claims = read_claims(path) if path else []
    except (ValueError, OSError) as error:
        raise gr.Error(f"Couldn't read the file: {error}") from error
    table = analyze_all(detector, claims)
    return table, results_file(table)


def build_interface():
    with gr.Blocks(title="Hoax Detector") as demo:
        with gr.Tab("Single check"):
            text = gr.TextArea(label="Paste a headline or paragraph", lines=6)
            button = gr.Button("Analyze")
            report = gr.Markdown()
            button.click(check_one, inputs=text, outputs=report)

        with gr.Tab("Batch (one per line)"):
            lines = gr.TextArea(label="One claim per line", lines=10)
            button = gr.Button("Analyze all")
            table = gr.Dataframe(label="Results", headers=COLUMNS, interactive=False)
            download = gr.File(label="Download CSV", interactive=False)
            button.click(check_lines, inputs=lines, outputs=[table, download])

        with gr.Tab("Batch (upload a file)"):
            upload = gr.File(
                label="A .txt file (one claim per line), or .csv, .xlsx, .xls or .ods (claims in the first column)",
                file_types=[".txt", ".csv", ".xlsx", ".xls", ".ods"],
                type="filepath",
            )
            button = gr.Button("Analyze file")
            table = gr.Dataframe(label="Results", headers=COLUMNS, interactive=False)
            download = gr.File(label="Download CSV", interactive=False)
            button.click(check_file, inputs=upload, outputs=[table, download])
    return demo


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--share", action="store_true", help="also create a temporary public gradio.live link")
    args = parser.parse_args()
    build_interface().queue().launch(share=args.share)
