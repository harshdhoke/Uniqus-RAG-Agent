
from dataclasses import dataclass, field
from typing import Dict, List

@dataclass(frozen=True)
class Company:
    ticker: str
    cik: str
    names: List[str]

COMPANIES: Dict[str, Company] = {
    "GOOGL": Company(ticker="GOOGL", cik="1652044", names=["google", "alphabet", "googl"]),
    "MSFT":  Company(ticker="MSFT",  cik="789019",  names=["microsoft", "msft"]),
    "NVDA":  Company(ticker="NVDA",  cik="1045810", names=["nvidia", "nvda"]),
}

YEARS = [2022, 2023, 2024]

DATA_DIR = "data"
RAW_DIR = f"{DATA_DIR}/raw"
PROC_DIR = f"{DATA_DIR}/processed"
INDEX_DIR = f"{DATA_DIR}/index"

# Embedding model
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Chunking
TARGET_WORDS_PER_CHUNK = 800
OVERLAP_WORDS = 80

# Retrieval
TOP_K = 12
DIVERSIFY_BY = ["ticker", "year"]

# SEC
# Must be a descriptive user agent per SEC policy; read from env SEC_IDENTITY
import os
SEC_IDENTITY = os.getenv("SEC_IDENTITY", "Example Researcher example@example.com")
if SEC_IDENTITY == "Example Researcher example@example.com":
    print("[WARN] Please set environment variable SEC_IDENTITY to a descriptive string per SEC policy.")
