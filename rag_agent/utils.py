
from __future__ import annotations
from typing import Iterable, List, Dict, Any, Tuple
import re, math, os, json, hashlib

def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())

def split_into_paragraphs(text: str) -> List[str]:
    # Split on double newlines or long single newlines; preserve paragraphs
    paras = [p.strip() for p in re.split(r"\n\s*\n|\r\n\r\n", text) if p.strip()]
    if len(paras) <= 1:
        paras = [p.strip() for p in text.split("\n") if p.strip()]
    return paras

def word_count(s: str) -> int:
    return len((s or "").split())

def batched(iterable: Iterable, n: int) -> Iterable[List[Any]]:
    batch = []
    for x in iterable:
        batch.append(x)
        if len(batch) == n:
            yield batch
            batch = []
    if batch:
        yield batch

def hash_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()

def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def save_json(path: str, data: Any) -> None:
    ensure_dir(os.path.dirname(path))
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)

def load_json(path: str, default=None) -> Any:
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)

def approx_token_len(text: str) -> int:
    # Approximate tokens as 1.3 words per token (rough heuristic)
    # Here we just return word count; we target by words elsewhere.
    return word_count(text)
