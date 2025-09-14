
from __future__ import annotations
from typing import List, Dict, Any, Optional
import re, os
from .utils import split_into_paragraphs, word_count
from .config import TARGET_WORDS_PER_CHUNK, OVERLAP_WORDS

SECTION_PAT = re.compile(r"\b(Item\s+(?:1A|1B|7A?|8))\b", re.IGNORECASE)

def label_section(par: str) -> str:
    m = SECTION_PAT.search(par or "")
    if m:
        return m.group(1).upper().replace("  ", " ")
    # Heuristic keywords
    s = (par[:120] or "").lower()
    if "management's discussion" in s or "md&a" in s:
        return "ITEM 7"
    if "financial statements" in s:
        return "ITEM 8"
    if "risk factor" in s:
        return "ITEM 1A"
    return "GENERAL"

def chunk_document(text: str, meta: Dict[str, Any]) -> List[Dict[str, Any]]:
    paras = split_into_paragraphs(text)
    # Attach section label per paragraph
    labeled = [(p, label_section(p)) for p in paras]

    chunks = []
    cur_words = 0
    cur_text = []
    cur_sections = []
    def flush():
        nonlocal cur_text, cur_sections, cur_words
        if cur_text:
            chunk_text = "\n".join(cur_text).strip()
            if chunk_text:
                chunks.append({
                    **meta,
                    "text": chunk_text,
                    "section": cur_sections[0] if cur_sections else "GENERAL",
                    "words": word_count(chunk_text),
                })
        cur_text = []
        cur_sections = []
        cur_words = 0

    for i, (p, sec) in enumerate(labeled):
        w = word_count(p)
        if cur_words + w > TARGET_WORDS_PER_CHUNK and cur_text:
            flush()
            # add overlap from previous chunk
            if OVERLAP_WORDS > 0:
                # take tail words of previous paragraph(s)
                tail_words = " ".join(" ".join(cur_text).split()[-OVERLAP_WORDS:])
                if tail_words:
                    cur_text = [tail_words]
                    cur_sections = [sec]
                    cur_words = word_count(tail_words)
        cur_text.append(p)
        cur_sections.append(sec)
        cur_words += w
    flush()
    # Attach chunk_id
    for idx, c in enumerate(chunks):
        c["chunk_id"] = f"{meta['ticker']}_{meta['year']}_{idx:05d}"
    return chunks
