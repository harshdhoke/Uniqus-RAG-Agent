# chunker.py
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
import re
from .utils import split_into_paragraphs, word_count
from .config import TARGET_WORDS_PER_CHUNK, OVERLAP_WORDS

# Detect common 10-K section labels for lightweight section tagging
SECTION_PAT = re.compile(r"\b(Item\s+(?:1A|1B|7A?|8))\b", re.IGNORECASE)

def label_section(par: str) -> str:

    if not par:
        return "GENERAL"
    m = SECTION_PAT.search(par)
    if m:
        return m.group(1).upper().replace("  ", " ")
    s = (par[:200] or "").lower()
    if "management's discussion" in s or "md&a" in s:
        return "ITEM 7"
    if "quantitative and qualitative disclosures about market risk" in s:
        return "ITEM 7A"
    if "financial statements" in s:
        return "ITEM 8"
    if "risk factors" in s:
        return "ITEM 1A"
    return "GENERAL"


TABLE_BLOCK_RE = re.compile(r"\[TABLE\][\s\S]*?\[/TABLE\]")

def _split_table_aware(text: str) -> List[str]:
    parts: List[str] = []
    idx = 0
    for m in TABLE_BLOCK_RE.finditer(text or ""):
        prefix = text[idx:m.start()]
        if prefix.strip():
            parts.extend(split_into_paragraphs(prefix))
        # Keep the whole table block intact
        parts.append(m.group(0))
        idx = m.end()
    tail = text[idx:]
    if tail.strip():
        parts.extend(split_into_paragraphs(tail))
    # Remove empties
    return [p for p in parts if p and p.strip()]

# --- Chunking core ---

def _flush_chunk(chunks: List[Dict[str, Any]],
                 cur_text: List[str],
                 cur_sections: List[str],
                 meta: Dict[str, Any]) -> None:
    """Append a completed chunk into the output list."""
    chunk_text = "\n\n".join([t for t in cur_text if t and t.strip()]).strip()
    if not chunk_text:
        return
    section = cur_sections[0] if cur_sections else "GENERAL"
    chunks.append({
        **meta,
        "text": chunk_text,
        "section": section,
        "words": word_count(chunk_text),
    })

def chunk_document(full_text: Any, meta: Dict[str, Any]) -> List[Dict[str, Any]]:

    # --- Backward compatibility & robustness ---
    # If caller passed a dict as the first arg (e.g., extract_text result), use its 'text'
    if isinstance(full_text, dict):
        if "text" in full_text and isinstance(full_text["text"], str):
            full_text = full_text["text"]
        elif "content" in full_text and isinstance(full_text["content"], str):
            full_text = full_text["content"]
        else:
            raise TypeError("chunk_document expected first argument to be str or a dict containing a 'text' field.")

    # If text and meta were swapped by mistake: chunk_document(meta, text)
    if not isinstance(full_text, str) and isinstance(meta, str):
        full_text, meta = meta, {}  # fall back to empty meta if the original meta was actually the text

    if not isinstance(full_text, str):
        raise TypeError(f"chunk_document expected text str, got {type(full_text).__name__}")

    chunks: List[Dict[str, Any]] = []
    if not full_text or not full_text.strip():
        return chunks

    # 1) Table-aware paragraph split
    paragraphs = _split_table_aware(full_text)

    # 2) Lightweight section labeling per paragraph
    labeled: List[Tuple[str, str]] = [(p, label_section(p)) for p in paragraphs]

    # 3) Accumulate paragraphs until reaching the target size, then flush
    cur_text: List[str] = []
    cur_sections: List[str] = []
    cur_words = 0

    def flush():
        nonlocal cur_text, cur_sections, cur_words
        _flush_chunk(chunks, cur_text, cur_sections, meta)
        cur_text = []
        cur_sections = []
        cur_words = 0

    for p, sec in labeled:
        w = word_count(p)

        # If adding this paragraph would exceed the target and we already have content, flush
        if cur_words > 0 and (cur_words + w > TARGET_WORDS_PER_CHUNK):
            flush()
            # Add overlap from the end of the previous chunk to the new one
            if OVERLAP_WORDS > 0 and chunks:
                tail_words = " ".join(chunks[-1]["text"].split()[-OVERLAP_WORDS:])
                if tail_words:
                    cur_text = [tail_words]
                    cur_sections = [chunks[-1]["section"]]
                    cur_words = word_count(tail_words)

        cur_text.append(p)
        cur_sections.append(sec)
        cur_words += w

    # Flush any remainder
    flush()

    # 4) Assign deterministic chunk_ids using ticker/year/index if available
    ticker = str(meta.get("ticker", "UNK")) if isinstance(meta, dict) else "UNK"
    year = str(meta.get("year", "NA")) if isinstance(meta, dict) else "NA"
    for idx, c in enumerate(chunks):
        c["chunk_id"] = f"{ticker}_{year}_{idx:05d}"

    return chunks
