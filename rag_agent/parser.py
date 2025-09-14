
from __future__ import annotations
import os, re
from typing import Dict, Any, List, Optional, Tuple
from bs4 import BeautifulSoup

def _html_to_text(html_bytes: bytes) -> str:
    soup = BeautifulSoup(html_bytes, "lxml")
    # Remove scripts/styles
    for tag in soup(["script","style","noscript"]):
        tag.decompose()
    # Keep headings to preserve section anchors
    text = soup.get_text(" ")
    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text

def _pdf_to_text(path: str) -> Tuple[str, List[Tuple[int,int]]]:
    # Returns (text, page_offsets) where page_offsets are (start_char, end_char) for each page
    import pdfplumber
    pages = []
    text_parts = []
    offset = 0
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages):
            t = page.extract_text(x_tolerance=2, y_tolerance=2) or ""
            t = re.sub(r"\s+", " ", t).strip()
            text_parts.append(t)
            start = offset
            offset += len(t) + 1
            pages.append((start, offset))
    return "\n".join(text_parts), pages

def extract_text(path: str) -> Dict[str, Any]:
    ext = path.split(".")[-1].lower()
    if ext in {"html", "htm"}:
        with open(path, "rb") as f:
            html_bytes = f.read()
        text = _html_to_text(html_bytes)
        return {"text": text, "pages": None}
    elif ext == "pdf":
        text, page_offsets = _pdf_to_text(path)
        return {"text": text, "pages": page_offsets}
    else:
        # Attempt to read as text
        with open(path, "rb") as f:
            data = f.read()
        try:
            text = data.decode("utf-8", errors="ignore")
        except Exception:
            text = data.decode("latin-1", errors="ignore")
        text = re.sub(r"\s+", " ", text).strip()
        return {"text": text, "pages": None}
