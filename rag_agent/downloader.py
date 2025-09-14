
from __future__ import annotations
import os
from typing import Dict, List, Tuple
from .config import COMPANIES, YEARS, RAW_DIR
from .edgar import download_10k

def download_all(years: List[int] = YEARS, force: bool = False) -> Dict[Tuple[str,int], str]:
    results = {}
    os.makedirs(RAW_DIR, exist_ok=True)
    for ticker, info in COMPANIES.items():
        for y in years:
            out_candidates = [f for f in os.listdir(RAW_DIR) if f.startswith(info.cik + f"_{y}.")]
            if out_candidates and not force:
                results[(ticker,y)] = os.path.join(RAW_DIR, out_candidates[0])
                continue
            print(f"[download] {ticker} {y}")
            path = download_10k(info.cik, y, RAW_DIR)
            if path:
                results[(ticker,y)] = path
            else:
                print(f"[warn] No 10-K found for {ticker} {y}")
    return results
