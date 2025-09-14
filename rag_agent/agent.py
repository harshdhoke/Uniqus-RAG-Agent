
from __future__ import annotations
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from .config import COMPANIES, YEARS

COMPANY_SYNS = {name: t for t, c in COMPANIES.items() for name in c.names}

@dataclass
class SubQuery:
    text: str
    ticker: Optional[str] = None
    year: Optional[int] = None
    kind: str = "generic"  # e.g., metric, segment, percent, growth, ai

@dataclass
class Plan:
    original_query: str
    sub_queries: List[SubQuery] = field(default_factory=list)
    goal: str = "answer"
    expects_numeric: bool = False

YEAR_PAT = re.compile(r"\b(20(?:22|23|24))\b")
PCT_PAT = re.compile(r"\b(percent|percentage|% share|share of)\b", re.IGNORECASE)

def detect_ticker(fragment: str) -> Optional[str]:
    s = fragment.lower()
    # direct ticker mention
    for t in COMPANIES:
        if t.lower() in s:
            return t
    # name synonyms
    for name, t in COMPANY_SYNS.items():
        if name in s:
            return t
    return None

def parse_years(q: str) -> List[int]:
    years = [int(y) for y in YEAR_PAT.findall(q)]
    # Deduplicate and sort
    return sorted(set(years))

def agent_plan(query: str) -> Plan:
    q = query.strip()
    years = parse_years(q)
    lc = q.lower()

    # YoY growth pattern: "... grow from 2022 to 2023 ..."
    m = re.search(r"\bfrom\s+(20\d{2})\s+(?:to|\-\>)\s+(20\d{2})\b", lc)
    if m:
        y0, y1 = int(m.group(1)), int(m.group(2))
        t = detect_ticker(lc)
        # metric or segment
        # try to detect segment like 'data center', 'cloud', 'advertising'
        seg = None
        if "data center" in lc: seg = "data center"
        if "cloud" in lc: seg = "cloud" if seg is None else seg
        metric = seg + " revenue" if seg else "revenue"
        subs = [SubQuery(text=f"{t or ''} {metric} {y0}", ticker=t, year=y0, kind="metric"),
                SubQuery(text=f"{t or ''} {metric} {y1}", ticker=t, year=y1, kind="metric") ]
        return Plan(original_query=q, sub_queries=subs, goal="growth", expects_numeric=True)

    # Cross-company: "Which company had the highest X in YEAR?"
    m2 = re.search(r"\bwhich\s+company\b.*\bhighest\b\s+(.*?)\s+(?:in|for)\s+(20\d{2})", lc)
    if m2:
        metric = m2.group(1).strip()
        y = int(m2.group(2))
        subs = [SubQuery(text=f"{t} {metric} {y}", ticker=t, year=y, kind="metric") for t in COMPANIES.keys()]
        return Plan(original_query=q, sub_queries=subs, goal="argmax", expects_numeric=True)

    # Segment share: "What percentage of Google's 2023 revenue came from cloud?"
    if PCT_PAT.search(lc) and "revenue" in lc:
        t = detect_ticker(lc)
        y = years[-1] if years else None
        # detect segment
        seg = None
        if "cloud" in lc: seg = "cloud"
        elif "advertising" in lc: seg = "advertising"
        elif "data center" in lc: seg = "data center"
        # subqueries: segment revenue and total revenue
        subs = []
        if t and y and seg:
            subs = [
                SubQuery(text=f"{t} {seg} revenue {y}", ticker=t, year=y, kind="segment"),
                SubQuery(text=f"{t} total revenue {y}", ticker=t, year=y, kind="metric"),
            ]
            return Plan(original_query=q, sub_queries=subs, goal="ratio", expects_numeric=True)

    # AI strategy / risks compare across companies in a given year
    if ("ai" in lc and ("strategy" in lc or "investment" in lc or "risk" in lc or "risks" in lc)) and years:
        y = years[-1]
        subs = [SubQuery(text=f"{t} AI {('investments' if 'investment' in lc else 'risks')} {y}", ticker=t, year=y, kind="ai") for t in COMPANIES.keys()]
        return Plan(original_query=q, sub_queries=subs, goal="qual_compare", expects_numeric=False)

    # Basic metric: "What was Microsoft's total revenue in 2023?"
    t = detect_ticker(lc)
    if t and years:
        # detect metric
        metric = None
        if "total revenue" in lc or "revenue" in lc:
            metric = "total revenue" if "total revenue" in lc else "revenue"
        elif "operating margin" in lc:
            metric = "operating margin"
        elif "gross margin" in lc:
            metric = "gross margin"
        elif "r&d" in lc or "research and development" in lc:
            metric = "R&D expense"
        elif "cloud" in lc:
            metric = "cloud revenue"
        elif "data center" in lc:
            metric = "data center revenue"
        if metric:
            subs = [SubQuery(text=f"{t} {metric} {years[-1]}", ticker=t, year=years[-1], kind="metric") ]
            return Plan(original_query=q, sub_queries=subs, goal="single", expects_numeric=True)

    # Fallback: query as-is
    return Plan(original_query=q, sub_queries=[SubQuery(text=q)], goal="answer", expects_numeric=False)
