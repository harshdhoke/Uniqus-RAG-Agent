# Design Doc (≤1 page)

## Chunking
- Parse HTML/PDF into paragraphs; detect major section anchors (e.g., "Item 7", "Item 8", "Item 1A").
- Use paragraph grouping to target ~800–1200 tokens equivalent (approximate by 600–900 words).
- Include a small overlap (~80 words) between adjacent chunks for continuity.
- Store metadata: company, ticker, year, section, source_path, chunk_id, (pdf page start/end when available).

## Embeddings
- Use `sentence-transformers/all-MiniLM-L6-v2` for speed + quality trade-off (384-d). No API keys required.
- Persist FAISS index; store sidecar JSON with metadata & model name. Ensure deterministic rebuilds via hash of inputs.

## Agent / Decomposition
- Rule-based templates detect patterns:
  - Single-company metric (e.g., total revenue 2023)
  - YoY growth (X 2022 → 2023)
  - Cross-company argmax/argmin for a metric in year
  - Segment share: segment / total
  - AI strategy / risks: keyword expansion + collect qualitative snippets
- Generate sub-queries per company/year/segment, execute retrievals, and synthesize results.
- Attempt numeric parsing via regex patterns for currency, percentages, and tabular phrases.

## Retrieval & Synthesis
- Top-k vector search; rerank by keyword proximity (RapidFuzz) and entity/year match.
- Diversify by company/year to avoid single-document dominance.
- Compose grounded JSON with explicit `sub_queries` and `sources` (excerpts).

## Engineering
- Simple CLI: `python main.py --build`, `--ask "<question>"`
- Modules separated by concern: downloader, parser, chunker, embeddings, vectorstore, agent, query engine.
- Few dependencies; all CPU-friendly.
