
from __future__ import annotations
import os, json
from typing import List, Dict, Any, Tuple
import numpy as np
import faiss

class VectorStore:
    def __init__(self, dim: int):
        self.dim = dim
        self.index = faiss.IndexFlatIP(dim)  # cosine if vectors are normalized
        self.meta: List[Dict[str, Any]] = []
        self.embeddings: List[np.ndarray] = []

    def add(self, embs: np.ndarray, metas: List[Dict[str, Any]]):
        assert embs.shape[0] == len(metas)
        self.index.add(embs)
        self.embeddings.append(embs)
        self.meta.extend(metas)

    def search(self, query_vec: np.ndarray, top_k: int = 10) -> List[Tuple[float, Dict[str, Any]]]:
        D, I = self.index.search(query_vec, top_k)
        res = []
        for score, idx in zip(D[0], I[0]):
            if idx == -1:
                continue
            res.append((float(score), self.meta[idx]))
        return res

    def save(self, dir_path: str, model_name: str):
        os.makedirs(dir_path, exist_ok=True)
        # Merge embeddings list to a single matrix
        if self.embeddings:
            mat = np.vstack(self.embeddings).astype(np.float32)
        else:
            mat = np.zeros((0, self.dim), dtype=np.float32)
        faiss.write_index(self.index, os.path.join(dir_path, "faiss.index"))
        # Metadata
        with open(os.path.join(dir_path, "meta.json"), "w") as f:
            json.dump(self.meta, f, indent=2)
        with open(os.path.join(dir_path, "info.json"), "w") as f:
            json.dump({"dim": self.dim, "model": model_name, "count": len(self.meta)}, f, indent=2)

    @classmethod
    def load(cls, dir_path: str):
        with open(os.path.join(dir_path, "info.json")) as f:
            info = json.load(f)
        vs = cls(dim=info["dim"])
        vs.index = faiss.read_index(os.path.join(dir_path, "faiss.index"))
        with open(os.path.join(dir_path, "meta.json")) as f:
            vs.meta = json.load(f)
        return vs
