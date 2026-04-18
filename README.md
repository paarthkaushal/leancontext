# ⬡ LeanContext

A fully local, no-API-key RAG (Retrieval-Augmented Generation) pipeline for querying your documents. Drop in files, ask questions, get answers — everything runs on your machine.

---

## What it does

LeanContext lets you chat with your documents using a hybrid search approach that combines semantic vector search and keyword (BM25) search for better retrieval accuracy. All processing happens locally — no data leaves your machine.

---

## Stack

| Layer | Tool |
|---|---|
| UI | Streamlit |
| Chunking | Chonkie (TokenChunker) |
| Embeddings | FastEmbed — `BAAI/bge-small-en-v1.5` (no PyTorch) |
| Vector + Keyword Store | DuckDB (VSS + FTS extensions) |
| LLM | Ollama (any local model) |

---

## Supported File Types

| Type | Formats |
|---|---|
| Structured | `.csv` `.tsv` `.json` `.jsonl` `.xlsx` `.xls` |
| Unstructured | `.txt` `.md` `.pdf` `.docx` |

---

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed and running
- A model pulled in Ollama, e.g:

```bash
ollama pull qwen
```

---

## Installation

```bash
# clone the repo
git clone https://github.com/yourusername/leancontext.git
cd leancontext

# install dependencies
pip install streamlit polars fastembed chonkie duckdb charset-normalizer pymupdf python-docx rank-bm25 fastexcel
```

---

## Run

```bash
streamlit run app.py
```

Then open `http://localhost:8501` in your browser.

---

## Usage

1. **Sidebar** — set your Ollama server URL, model name, chunk size and overlap
2. **Upload tab** — drop your files and hit Index
3. **Chat tab** — ask anything about your documents
4. Hit **Apply & Reset** in the sidebar to change settings or clear the index

---

## Project Structure

```
leancontext/
├── app.py            # Streamlit UI
├── rag.py            # RAG engine (embed, store, search, generate)
├── structured.py     # Structured file ingestion (csv, excel, json...)
└── unstructured.py   # Unstructured file ingestion (pdf, docx, txt...)
```

---

## Notes

- First run downloads the embedding model (~40MB) to a local `models/` folder
- `rag.db` is created locally to store chunks and vectors
- Neither the model folder nor the database are committed to git
