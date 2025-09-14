
from __future__ import annotations
import time, re, os
from typing import Dict, List, Optional, Tuple
import requests
from bs4 import BeautifulSoup
from .config import SEC_IDENTITY

HEADERS = {
    "User-Agent": SEC_IDENTITY,
    "Accept-Encoding": "gzip, deflate",
    "Host": "www.sec.gov",
}

BASE = "https://www.sec.gov"
BROWSE = BASE + "/cgi-bin/browse-edgar"

def throttle():
    time.sleep(0.25)  # be gentle

def find_10k_documents_page(cik: str, year: int) -> Optional[str]:
    # Query browse-edgar for the company's 10-K filings
    params = {
        "CIK": cik,
        "type": "10-K",
        "owner": "exclude",
        "count": "100",
        "action": "getcompany",
    }
    throttle()
    r = requests.get(BROWSE, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    # The results table contains rows; find rows where "Filing Date" starts with the target year
    table = soup.find("table", class_="tableFile2")
    if not table:
        return None
    docs_url = None
    for row in table.find_all("tr"):
        cols = row.find_all("td")
        if len(cols) >= 5:
            filing_type = cols[0].get_text(strip=True).upper()
            filing_date = cols[3].get_text(strip=True)
            if filing_type in {"10-K", "FORM 10-K"} and filing_date.startswith(str(year)):
                a = cols[1].find("a")  # documents link
                if a and a.get("href"):
                    docs_url = BASE + a["href"]
                    break
    return docs_url

def pick_primary_10k_doc(docs_page_url: str) -> Optional[Tuple[str, str]]:
    # Return (absolute_url, file_name) for the 10-K document (HTML preferred; else PDF/htm)
    throttle()
    r = requests.get(docs_page_url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")
    table = soup.find("table", class_="tableFile", summary=re.compile("Document Format"))
    if not table:
        return None
    candidates = []  # (priority, url, filename, type)
    for row in table.find_all("tr"):
        cols = row.find_all("td")
        if len(cols) >= 4:
            type_cell = cols[3].get_text(strip=True).upper()
            doc_link = cols[2].find("a")
            file_name = cols[2].get_text(strip=True)
            if not doc_link or not doc_link.get("href"):
                continue
            url = BASE + doc_link["href"]
            # We prefer the row whose Type is exactly 10-K / FORM 10-K and file ext is html/htm
            ext = (file_name.split(".")[-1] or "").lower()
            is_primary = (type_cell in {"10-K", "FORM 10-K"})
            priority = 0
            if is_primary and ext in {"html", "htm"}:
                priority = 100
            elif is_primary and ext in {"pdf"}:
                priority = 90
            elif ext in {"html", "htm"}:
                priority = 80
            elif ext == "pdf":
                priority = 70
            else:
                priority = 10
            candidates.append((priority, url, file_name, type_cell))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    _, url, filename, _ = candidates[0]
    return url, filename

def download_10k(cik: str, year: int, out_dir: str) -> Optional[str]:
    docs_page = find_10k_documents_page(cik, year)
    if not docs_page:
        return None
    sel = pick_primary_10k_doc(docs_page)
    if not sel:
        return None
    url, filename = sel
    throttle()
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    ext = filename.split(".")[-1].lower()
    # Normalize extension
    if "html" in ext:
        ext = "html"
    elif ext not in {"html", "pdf", "htm"}:
        # default to html if unknown
        ext = "html"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{cik}_{year}.{ext}")
    with open(out_path, "wb") as f:
        f.write(r.content)
    return out_path
