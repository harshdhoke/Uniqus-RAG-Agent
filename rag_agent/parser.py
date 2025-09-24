# parser.py
from __future__ import annotations
import os
import re
from typing import Dict, Any, List, Optional, Tuple

from bs4 import BeautifulSoup


def _extract_rows(table_tag) -> List[List[str]]:

    rows: List[List[str]] = []
    # Prefer sections if present
    sections = table_tag.find_all(["thead", "tbody", "tfoot"])
    if not sections:
        sections = [table_tag]

    for sec in sections:
        for tr in sec.find_all("tr"):
            cells = tr.find_all(["th", "td"])
            # Clean cell text
            row = []
            for c in cells:
                # Remove nested tables to avoid recursion explosion
                for nested in c.find_all("table"):
                    nested.decompose()
                text = c.get_text(" ", strip=True)
                # Collapse internal whitespace
                text = re.sub(r"\s+", " ", text)
                row.append(text)
            # Keep even if empty—we’ll filter later
            rows.append(row)

    # Filter out fully empty rows
    cleaned = []
    for r in rows:
        if any(cell.strip() for cell in r):
            cleaned.append(r)
    return cleaned


def _table_md_from_bs(table_tag) -> str:

    # Find first row and check if it uses th
    first_tr = table_tag.find("tr")
    has_explicit_header = False
    if first_tr:
        has_explicit_header = any(th.name == "th" for th in first_tr.find_all(["th", "td"]))

    rows = _extract_rows(table_tag)
    if not rows:
        return ""

    # Determine column count
    max_cols = max((len(r) for r in rows), default=0)
    if max_cols == 0:
        return ""

    # Build header
    header: List[str]
    body_rows: List[List[str]]

    if has_explicit_header:
        # Use the first non-empty row as header
        header_row = next((r for r in rows if any(cell.strip() for cell in r)), [])
        header = [(cell if cell else "") for cell in header_row] + [""] * (max_cols - len(header_row))
        # Body is the rest (excluding that first non-empty row)
        used_header = False
        body_rows = []
        for r in rows:
            if (not used_header) and r is header_row:
                used_header = True
                continue
            if not any(cell.strip() for cell in r):
                continue
            body_rows.append([(cell if cell else "") for cell in r] + [""] * (max_cols - len(r)))
    else:
        # Synthesize header
        header = [f"Col{i}" for i in range(1, max_cols + 1)]
        body_rows = [[(cell if cell else "") for cell in r] + [""] * (max_cols - len(r)) for r in rows]

    # Build Markdown
    header_line = "| " + " | ".join(header) + " |"
    sep_line = "| " + " | ".join(["---"] * max_cols) + " |"
    body_lines = []
    for r in body_rows:
        body_lines.append("| " + " | ".join(r) + " |")

    md = "\n".join([header_line, sep_line, *body_lines]).strip()
    return md


def _html_to_text_with_tables(html_bytes: bytes) -> str:

    soup = BeautifulSoup(html_bytes, "lxml")

    # Remove non-content elements
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    # Replace each <table> with a Markdown block
    for tbl in soup.find_all("table"):
        md = _table_md_from_bs(tbl)
        if not md:
            md = "(unparsed table)"
        block = f"\n\n[TABLE]\n{md}\n[/TABLE]\n\n"
        # Replace the table with a text node carrying our block
        tbl.replace_with(soup.new_string(block))

    # Extract text including injected table blocks
    text = soup.get_text(" ")

    # Normalize whitespace while preserving [TABLE] blocks
    parts = re.split(r"(\[TABLE\][\s\S]*?\[/TABLE\])", text)
    for i, p in enumerate(parts):
        if p.startswith("[TABLE]"):
            # Keep table block exactly as-is
            continue
        parts[i] = re.sub(r"\s+", " ", p).strip()

    out = " ".join([p for p in parts if p is not None]).strip()
    return out


def _pdf_to_text(path: str) -> Tuple[str, List[Tuple[int, int]]]:

    import pdfplumber

    pages: List[Tuple[int, int]] = []
    text_parts: List[str] = []
    offset = 0

    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text(x_tolerance=2, y_tolerance=2) or ""
            t = re.sub(r"\s+", " ", t).strip()
            text_parts.append(t)
            start = offset
            offset += len(t) + 1
            pages.append((start, offset))

    return "\n".join(text_parts), pages


def extract_text(path: str) -> Dict[str, Any]:

    ext = (path.rsplit(".", 1)[-1] if "." in path else "").lower()

    if ext in {"html", "htm"}:
        with open(path, "rb") as f:
            html_bytes = f.read()
        text = _html_to_text_with_tables(html_bytes)
        return {"text": text, "pages": None}

    elif ext == "pdf":
        text, page_offsets = _pdf_to_text(path)
        return {"text": text, "pages": page_offsets}

    else:
        # Fallback: treat as text-like
        with open(path, "rb") as f:
            data = f.read()
        try:
            text = data.decode("utf-8", errors="ignore")
        except Exception:
            text = data.decode("latin-1", errors="ignore")
        text = re.sub(r"\s+", " ", text).strip()
        return {"text": text, "pages": None}
