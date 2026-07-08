#!/usr/bin/env python3
import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from pypdf import PdfReader

OLLAMA_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2:3b"


def extract_text(pdf_path: str) -> str:
    try:
        reader = PdfReader(pdf_path)
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
        return "\n\n".join(pages)
    except Exception as e:
        raise RuntimeError(f"Failed to extract text from PDF: {e}")


def summarize(
    text: str, model: str, style: str, max_chars: int = 8000
) -> str:
    style_prompts = {
        "concise": (
            "Summarize this document in 3-5 sentences. "
            "Be concise and focus on key takeaways."
        ),
        "detailed": (
            "Provide a detailed summary of this document covering "
            "all major points, arguments, and conclusions."
        ),
        "bullets": (
            "Summarize this document as bullet points covering "
            "the main topics and findings."
        ),
    }
    prompt = style_prompts.get(style, style_prompts["concise"])
    full_prompt = f"{prompt}\n\nDocument:\n{text[:max_chars]}"

    payload = json.dumps({
        "model": model,
        "prompt": full_prompt,
        "stream": False,
        "options": {"num_ctx": 8192, "temperature": 0.3},
    }).encode()

    req = urllib.request.Request(
        f"{OLLAMA_HOST}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        if "model" in body.lower() and "not found" in body.lower():
            raise RuntimeError(
                f"Model '{model}' not found. Run: ollama pull {model}"
            )
        raise RuntimeError(f"Ollama HTTP error {e.code}: {body}")
    except urllib.error.URLError:
        raise RuntimeError(
            f"Cannot connect to Ollama at {OLLAMA_HOST}. "
            f"Make sure 'ollama serve' is running."
        )
    except json.JSONDecodeError:
        raise RuntimeError("Ollama returned an invalid response.")

    return result.get("response", "").strip()


def main():
    parser = argparse.ArgumentParser(
        description="Local PDF summarizer using Ollama"
    )
    parser.add_argument("pdf", help="Path to the PDF file")
    parser.add_argument(
        "-m",
        "--model",
        default=DEFAULT_MODEL,
        help=f"Ollama model (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "-s",
        "--style",
        choices=["concise", "detailed", "bullets"],
        default="concise",
        help="Summary style",
    )
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"Error: file not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Extracting text from {pdf_path.name}...", file=sys.stderr)
    try:
        text = extract_text(str(pdf_path))
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if not text.strip():
        print(
            "Error: no text could be extracted from this PDF",
            file=sys.stderr,
        )
        sys.exit(1)

    word_count = len(text.split())
    print(f"Extracted {word_count} words. Summarizing...", file=sys.stderr)

    try:
        summary = summarize(text, args.model, args.style)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(summary)


if __name__ == "__main__":
    main()
