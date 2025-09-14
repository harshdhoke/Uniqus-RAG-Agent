
from __future__ import annotations
import os, json
from typing import Dict, Any, List
from tqdm import tqdm
from .config import RAW_DIR, PROC_DIR, INDEX_DIR, COMPANIES, YEARS, EMBEDDING_MODEL
from .parser import extract_text
from .chunker import chunk_document
from .embeddings import EmbeddingModel
from .vectorstore import VectorStore

def build(process_years = YEARS):
    os.makedirs(PROC_DIR, exist_ok=True)
    os.makedirs(INDEX_DIR, exist_ok=True)

    # Collect raw files by CIK_year.*
    files = []
    cik_to_ticker = {c.cik: t for t, c in COMPANIES.items()}
    for fn in os.listdir(RAW_DIR):
        for y in process_years:
            if f"_{y}." in fn:
                files.append(os.path.join(RAW_DIR, fn))

    # Extract & chunk
    all_chunks = []
    for path in tqdm(files, desc="Parsing & chunking"):
        base = os.path.basename(path)
        cik = base.split("_")[0]
        year = int(base.split("_")[1].split(".")[0])
        ticker = cik_to_ticker.get(cik, "UNK")
        ext_data = extract_text(path)
        text = ext_data.get("text", "")
        meta_doc = {"ticker": ticker, "year": year, "source_path": path}
        chunks = chunk_document(text, meta_doc)
        all_chunks.extend(chunks)

    # Embed & index
    embedder = EmbeddingModel(EMBEDDING_MODEL)
    store = VectorStore(dim=embedder.dim)

    batch_size = 64
    for i in tqdm(range(0, len(all_chunks), batch_size), desc="Embedding"):
        batch = all_chunks[i:i+batch_size]
        embs = embedder.encode([b["text"] for b in batch])
        store.add(embs, batch)

    store.save(INDEX_DIR, EMBEDDING_MODEL)
    # Save a doc manifest
    with open(os.path.join(INDEX_DIR, "manifest.json"), "w") as f:
        json.dump({"chunks": len(all_chunks), "docs": len(files)}, f, indent=2)

    return {"chunks": len(all_chunks), "docs": len(files)}
