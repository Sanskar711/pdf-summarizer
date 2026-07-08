# PDF Chat & Summarizer

A fully local PDF parser, summarizer, and Q&A tool powered by Ollama.  
All processing runs on your machine — **no data ever leaves your computer**.

---

## Use Case

This tool is designed for anyone who needs to extract, summarize, or ask questions about PDF content **without sending data to third-party APIs**. Ideal for:

- **Legal documents** — contracts, NDAs, court filings
- **Medical records** — patient reports, lab results, clinical studies
- **Financial statements** — bank records, tax forms, audit reports
- **Internal company docs** — HR policies, strategy decks, technical specs
- **Academic papers** — pre-prints, peer reviews, confidential research
- **Personal documents** — passports, tax returns, medical history

---

## Features

- **PDF Text Extraction** — extracts clean text from any PDF
- **Chat with PDFs** — ask questions, get answers based *only* on the document
- **Summarization** — concise, detailed, or bullet-point summaries
- **Web UI** — Gradio-based interface for uploading and chatting
- **CLI** — command-line summarization for scripting / automation

---

## System Requirements

| Requirement | Minimum | Recommended |
|---|---|---|
| **OS** | macOS 12+ / Linux | macOS 14+ / Ubuntu 22.04+ |
| **CPU** | 4 cores | 8+ cores |
| **RAM** | 8 GB | 16 GB |
| **Storage** | 5 GB free | 10 GB+ free |
| **Python** | 3.10 | 3.13 |
| **Ollama** | 0.3.0+ | 0.5.0+ |

> Windows is not yet supported (Ollama required).

### Dependencies

- [Ollama](https://ollama.ai) — runs the LLM locally
- Python packages (see `requirements.txt`): `pypdf`, `gradio`

---

## Setup

```bash
# 1. Clone or enter the project
cd pdf-summarizer

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Install & start Ollama (if not already running)
#    https://ollama.ai/download
ollama serve

# 5. Pull the default model (first time only)
ollama pull llama3.2:3b
```

---

## Usage

### Web UI

```bash
python app.py
```

Open `http://127.0.0.1:7860` in your browser. Upload a PDF, then chat or summarize.

### CLI

```bash
python summarize.py path/to/document.pdf -s detailed
```

Options:

| Flag | Values | Default | Description |
|---|---|---|---|
| `-s` / `--style` | `concise`, `detailed`, `bullets` | `concise` | Summary style |
| `-m` / `--model` | any Ollama model name | `llama3.2:3b` | LLM to use |

---

## Project Structure

```
pdf-summarizer/
├── app.py              # Gradio web UI
├── summarize.py        # CLI summarizer
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## How It Works

1. **Extract** — `pypdf` reads the PDF and extracts all text
2. **Context** — text (up to ~8K chars) is sent as context to the LLM
3. **Generate** — Ollama runs `llama3.2:3b` (or your chosen model) locally
4. **Return** — the summary or answer is displayed in the UI or terminal

No API keys, no network calls to external services, no data leakage.

---

## Changing the Model

You can use any Ollama-compatible model:

```bash
ollama pull llama3.1:8b     # larger, more accurate
ollama pull mistral         # fast general-purpose
ollama pull phi             # lightweight
```

Then pass it to the tool:

```bash
python summarize.py doc.pdf -m llama3.1:8b
```

Or change `DEFAULT_MODEL` in `app.py` / `summarize.py`.
