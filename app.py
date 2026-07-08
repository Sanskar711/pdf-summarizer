#!/usr/bin/env python3
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

import gradio as gr
from pypdf import PdfReader

OLLAMA_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2:3b"
MAX_DOC_CHARS = 8000


def extract_text(pdf_path):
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


def ask_ollama(prompt, model=DEFAULT_MODEL):
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"num_ctx": 8192, "temperature": 0.2},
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
            msg = f"Model '{model}' not found. Run: ollama pull {model}"
        else:
            msg = f"Ollama HTTP error: {e.code} - {body}"
        raise RuntimeError(msg)
    except urllib.error.URLError:
        raise RuntimeError(
            f"Cannot connect to Ollama at {OLLAMA_HOST}. "
            f"Make sure 'ollama serve' is running."
        )
    except json.JSONDecodeError:
        raise RuntimeError("Ollama returned an invalid response.")
    return result.get("response", "").strip()


def load_pdf(file):
    if file is None:
        return None, "No PDF loaded"
    try:
        text = extract_text(file.name)
        if not text.strip():
            return None, "Could not extract text from this PDF"
        wc = len(text.split())
        return text, f"Loaded: {Path(file.name).name} ({wc} words)"
    except RuntimeError as e:
        return None, str(e)
    except Exception as e:
        return None, f"Unexpected error loading PDF: {e}"


def chat(message, doc_text):
    if not doc_text:
        return "Please upload a PDF first."
    context = doc_text[:MAX_DOC_CHARS]
    if len(doc_text) > MAX_DOC_CHARS:
        context += "\n\n[Note: document was truncated to fit context]"
    prompt = (
        f"You are a helpful assistant. Answer the user's question based ONLY on the document below.\n"
        f"If the answer is not in the document, say so.\n\n"
        f"--- Document ---\n{context}\n\n"
        f"--- Question ---\n{message}\n\n"
        f"Answer:"
    )
    try:
        return ask_ollama(prompt)
    except RuntimeError as e:
        return f"Error: {e}"


def summarize_doc(doc_text, style):
    if not doc_text:
        return "No PDF loaded."
    style_prompts = {
        "Concise": "Summarize this document in 3-5 sentences. Be concise.",
        "Detailed": "Provide a detailed summary of this document covering all major points.",
        "Bullets": "Summarize this document as bullet points.",
    }
    context = doc_text[:MAX_DOC_CHARS]
    prompt = f"{style_prompts[style]}\n\nDocument:\n{context}\n\nSummary:"
    try:
        return ask_ollama(prompt)
    except RuntimeError as e:
        return f"Error: {e}"


def check_ollama():
    try:
        req = urllib.request.Request(f"{OLLAMA_HOST}/api/tags")
        with urllib.request.urlopen(req, timeout=5):
            pass
        return None
    except Exception:
        return (
            "⚠️ Ollama is not running. Start it with: ollama serve\n"
            "Then pull a model: ollama pull llama3.2:3b"
        )


with gr.Blocks(title="PDF Chat & Summarizer") as demo:
    doc_state = gr.State(None)

    gr.Markdown("# PDF Chat & Summarizer")
    gr.Markdown(
        "Upload a PDF, then ask questions or get summaries — "
        "all local, no data leaves your machine."
    )

    ollama_warning = gr.Markdown(visible=False)

    with gr.Row():
        with gr.Column(scale=1):
            file_input = gr.File(label="Upload PDF", file_types=[".pdf"])
            load_btn = gr.Button("Load PDF", variant="primary")
            status = gr.Textbox(label="Status", interactive=False)

        with gr.Column(scale=2):
            with gr.Tabs():
                with gr.Tab("Chat"):
                    chatbot = gr.Chatbot(label="Conversation", height=400)
                    msg = gr.Textbox(
                        label="Ask about the PDF",
                        placeholder="What is this document about?",
                    )
                    clear = gr.Button("Clear Chat")

                with gr.Tab("Summarize"):
                    style = gr.Radio(
                        ["Concise", "Detailed", "Bullets"],
                        label="Style",
                        value="Concise",
                    )
                    sum_btn = gr.Button("Summarize")
                    summary_out = gr.Textbox(label="Summary", lines=10)

    demo.load(
        fn=lambda: (
            gr.update(visible=True, value=check_ollama())
            if check_ollama()
            else gr.update(visible=False)
        ),
        outputs=ollama_warning,
    )

    load_btn.click(fn=load_pdf, inputs=file_input, outputs=[doc_state, status])

    def respond(message, history, doc_text):
        history = history or []
        history.append({"role": "user", "content": message})
        try:
            answer = chat(message, doc_text)
        except Exception as e:
            answer = f"Error: {e}"
        history.append({"role": "assistant", "content": answer})
        return history, ""

    msg.submit(respond, [msg, chatbot, doc_state], [chatbot, msg])
    clear.click(lambda: [], None, chatbot)
    sum_btn.click(
        fn=summarize_doc, inputs=[doc_state, style], outputs=summary_out
    )

if __name__ == "__main__":
    print("Starting PDF Chat & Summarizer at http://127.0.0.1:7860")
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        theme=gr.themes.Soft(),
    )
