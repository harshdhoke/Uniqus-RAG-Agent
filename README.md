# Financial Q&A RAG with Agent Capabilities (Google, Microsoft, NVIDIA)

This repository contains a clean, practical implementation of a focused RAG system with simple agent capabilities that can answer financial questions from the **10‑K filings (2022–2024)** for Google (Alphabet/GOOGL), Microsoft (MSFT), and NVIDIA (NVDA).  
It supports query decomposition, multi‑step retrieval, and synthesis for comparative questions.

> Built to satisfy the *RAG Sprint Challenge* specification. See the assignment PDF for details.


## Quick Start

```bash
# 1) Create & activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate  # on Windows: .venv\Scripts\activate

# 2) Install dependencies
pip install -r requirements.txt

# 3) (SEC policy) set a descriptive User Agent for EDGAR requests
export SEC_IDENTITY="Your Name your.email@example.com"  # on Windows: setx SEC_IDENTITY "Your Name your.email@example.com"

# 4) (One-time) Download & index filings
python main.py --build

# 5) Ask questions (CLI)
python main.py --ask "Which company had the highest operating margin in 2023?"
python main.py --ask "How did NVIDIA’s data center revenue grow from 2022 to 2023?"
python main.py --ask "What percentage of Google’s revenue came from cloud in 2023?"
python main.py --ask "Compare AI investments mentioned by all three companies in 2024 10-Ks"
```

### What this builds
- `data/raw/` – downloaded 10‑K documents (HTML/PDF)
- `data/processed/` – extracted and chunked text
- `data/index/` – FAISS vector index + metadata

## Features
- **Downloader** for SEC EDGAR 10‑Ks (2022–2024) for GOOGL/MSFT/NVDA
- **Robust text extraction** (HTML preferred; PDF fallback)
- **Semantic chunking** (section-aware, paragraph-preserving)
- **Embeddings** via `sentence-transformers/all-MiniLM-L6-v2` (no API keys)
- **FAISS** in-memory/disk-persisted vector store
- **Agentic query engine** with:
  - Query decomposition (pattern/rule based; no LLM required)
  - Multi-step retrieval across companies/years/segments
  - Synthesis + lightweight numerical parsing
- **JSON output** including sources (company, year, excerpt, path)

## Supported Query Types
1. Basic metric: *“What was Microsoft’s total revenue in 2023?”*
2. YoY comparison: *“How did NVIDIA’s data center revenue grow from 2022 to 2023?”*
3. Cross-company: *“Which company had the highest operating margin in 2023?”*
4. Segment analysis: *“What percentage of Google’s revenue came from cloud in 2023?”*
5. AI strategy: *“Compare AI investments mentioned by all three companies in their 2024 10‑Ks.”*

Additional sample queries are in `demo.py`.

## Design Choices (TL;DR)
- **Chunking**: paragraph-based with section anchors; ~800–1200 tokens (approx. by words) per chunk; small overlap for context continuity.
- **Embeddings**: `all-MiniLM-L6-v2` chosen for fast CPU inference and solid performance on sentence/paragraph similarity.
- **Agent**: deterministic pattern recognizer for financial question templates; generates sub-queries and computes growth/ratios when possible.
- **Retrieval**: `top_k` semantic search + rerank by keyword proximity; diversified across company/year.
- **Sources**: we return compact excerpts (≤450 chars) for each cited chunk, plus the file path and section label.

## Notes
- The downloader attempts to fetch the **primary 10‑K document** (HTML preferred; otherwise PDF) from EDGAR "Documents" pages.
- If multiple documents exist for a given year, we pick the main 10‑K with type “10‑K” or “FORM 10‑K”.
- Page numbers for HTML are not available; for PDFs we record page ranges when possible.
- The pipeline is *single-run* and idempotent: re-running will skip files already present (unless `--force` is used).

## Demo
Run:
```bash
python demo.py
```
This will build the index if needed and then run a suite of sample questions, printing JSON answers to stdout and saving them to `data/sample_outputs.json`.

---

© 2025
