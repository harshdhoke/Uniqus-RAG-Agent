
from __future__ import annotations
from typing import List, Dict, Any, Tuple
from rapidfuzz import fuzz
import numpy as np
from .vectorstore import VectorStore
from .embeddings import EmbeddingModel
from .config import TOP_K, DIVERSIFY_BY

def diversify(results: List[Tuple[float, Dict[str,Any]]], by: List[str]) -> List[Tuple[float, Dict[str,Any]]]:
    seen = set()
    out = []
    for score, meta in results:
        key = tuple(meta.get(k) for k in by)
        if key in seen: 
            continue
        seen.add(key)
        out.append((score, meta))
    return out

class Retriever:
    def __init__(self, model_name: str, store: VectorStore):
        self.embedder = EmbeddingModel(model_name)
        self.store = store

    def search(self, query: str, top_k: int = TOP_K) -> List[Tuple[float, Dict[str,Any]]]:
        q = self.embedder.encode([query])
        res = self.store.search(q, top_k=top_k*3)  # overfetch
        # Rerank by keyword proximity
        reranked = []
        for score, meta in res:
            text = meta.get("text","")
            # Weighted combination: semantic + lexical fuzzy score
            kscore = fuzz.token_set_ratio(query, text) / 100.0
            combined = 0.5*score + 0.5*kscore
            reranked.append((combined, meta))
        reranked.sort(key=lambda x: x[0], reverse=True)
        # Diversify across ticker/year
        divers = diversify(reranked, by=DIVERSIFY_BY)
        return divers[:top_k]
