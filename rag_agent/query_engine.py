
from __future__ import annotations
import os, re, math, json
from typing import List, Dict, Any, Tuple
import numpy as np
from .config import EMBEDDING_MODEL, INDEX_DIR
from .retriever import Retriever
from .vectorstore import VectorStore
from .embeddings import EmbeddingModel
from .agent import agent_plan, SubQuery, Plan
import math

NUM_PAT = re.compile(r"(?:(?:\$\s*)?[\d]{1,3}(?:[,\s][\d]{3})*(?:\.\d+)?\s*(?:billion|million|thousand|bn|m|k)?|\$?\d+(?:\.\d+)?%|\d+(?:\.\d+)?\s*%)", re.IGNORECASE)

def parse_numbers(text: str) -> List[str]:
    return [m.group(0) for m in NUM_PAT.finditer(text)]

def normalize_number(s: str) -> float:
    # Convert strings like "$123.4 billion" -> float 123400000000
    s = s.replace(",", "").replace("$", "").strip()
    mult = 1.0
    s_l = s.lower()
    if "billion" in s_l or s_l.endswith("bn"):
        mult = 1e9
        s_l = s_l.replace("billion", "").replace("bn", "")
    elif "million" in s_l or s_l.endswith("m"):
        mult = 1e6
        s_l = s_l.replace("million", "").replace("m", "")
    elif "thousand" in s_l or s_l.endswith("k"):
        mult = 1e3
        s_l = s_l.replace("thousand", "").replace("k", "")
    s_l = s_l.replace("%", "").strip()
    try:
        return float(s_l) * mult
    except:
        return float('nan')

def percent_str(n: float) -> str:
    try:
        x = float(n)
    except Exception:
        return "N/A"
    if math.isnan(x) or math.isinf(x):
        return "N/A"

    # Heuristic rescale for over-multiplied percents
    if abs(x) > 10000:
        x = x / 10000.0
    elif abs(x) > 100:
        x = x / 100.0

    # Truncate to 2 decimals (floor toward zero)
    x = math.trunc(x * 100.0) / 100.0
    return f"{x:.2f}%"

def best_numeric_from_snippets(snips: List[str]) -> Tuple[str, float]:
    # Heuristic: choose the numeric token with max magnitude (revenues) or with % sign for margins
    candidates = []
    for s in snips:
        for tok in parse_numbers(s):
            val = normalize_number(tok)
            candidates.append((tok, val))
    # prefer % if any contain %
    pct = [(t,v) for (t,v) in candidates if '%' in t]
    if pct:
        # choose highest % (common for margins)
        tok, val = max(pct, key=lambda x: x[1])
        return tok, val
    if not candidates:
        return "", float('nan')
    tok, val = max(candidates, key=lambda x: x[1])
    return tok, val

def build_retriever() -> Retriever:
    store = VectorStore.load(INDEX_DIR)
    return Retriever(EMBEDDING_MODEL, store)

def answer_query(query: str) -> Dict[str, Any]:
    plan = agent_plan(query)
    retriever = build_retriever()
    answers = []
    sources = []
    for sq in plan.sub_queries:
        hits = retriever.search(sq.text, top_k=6)
        # Collect top two excerpts per subquery
        excerpts = []
        for score, meta in hits[:2]:
            txt = meta.get("text", "")
            excerpt = (txt[:450] + "...") if len(txt) > 450 else txt
            excerpts.append(excerpt)
            sources.append({
                "company": meta.get("ticker"),
                "year": meta.get("year"),
                "excerpt": excerpt,
                "section": meta.get("section"),
                "path": meta.get("source_path"),
            })
        tok, val = best_numeric_from_snippets(excerpts) if plan.expects_numeric else ("", float('nan'))
        answers.append({"sub_query": sq.text, "value_raw": tok, "value": val, "excerpts": excerpts})

    # Synthesize final
    final_answer = ""
    reasoning = ""

    if plan.goal == "single" and answers:
        final_answer = answers[0]["value_raw"] or "See sources"
        reasoning = "Retrieved metric from top relevant chunk."

    elif plan.goal == "growth" and len(answers) == 2:
        v0, v1 = answers[0]["value"], answers[1]["value"]
        if (not math.isnan(v0)) and (not math.isnan(v1)) and v0 != 0:
            abs_change = v1 - v0
            yoy = (v1 - v0) / v0 * 100.0
            final_answer = f"Change: {abs_change:,.0f} ({percent_str(yoy)})"
            reasoning = "Computed growth between figures extracted for the two years."
        else:
            final_answer = "Could not parse both values; see sources."
            reasoning = "Missing or unparsable numeric values."

    elif plan.goal == "ratio" and len(answers) == 2:
        num, den = answers[0]["value"], answers[1]["value"]
        if (not math.isnan(num)) and (not math.isnan(den)) and den != 0:
            pct = num / den * 100.0
            final_answer = percent_str(pct)
            reasoning = "Computed segment / total revenue share from extracted values."
        else:
            final_answer = "Could not parse needed values; see sources."
            reasoning = "Missing or unparsable numeric values."

    elif plan.goal == "argmax" and answers:
        # choose the subquery with highest numeric
        best = None
        for ans in answers:
            val = ans["value"]
            if math.isnan(val): 
                continue
            if (best is None) or (val > best["value"]):
                best = ans
        if best:
            # extract ticker from subquery text (first token)
            m = re.match(r"(\w+)\b", best["sub_query"]) 
            who = m.group(1) if m else "One company"
            final_answer = f"{who} with {best['value_raw']}"
            reasoning = "Compared the extracted metrics across companies and selected the maximum."
        else:
            final_answer = "Could not determine the highest value; see sources."
            reasoning = "Failed to parse numeric values across companies."

    elif plan.goal == "qual_compare" and answers:
        # qualitative comparison: return summarized bullets from excerpts
        bullets = []
        for ans in answers:
            who = "Unknown"
            for t in COMPANIES.keys():
                if t in ans["sub_query"]:
                    who = t
                    break
            snip = ans["excerpts"][0] if ans["excerpts"] else "(no excerpt)"
            bullets.append(f"- {who}: {snip}")
        final_answer = "\n".join(bullets)
        reasoning = "Collected relevant AI-related excerpts for each company."

    else:
        # Fallback: return top snippets from a single search on the original query
        hits = retriever.search(plan.original_query, top_k=4)
        for score, meta in hits:
            excerpt = meta.get("text", "")
            excerpt = (excerpt[:450] + "...") if len(excerpt) > 450 else excerpt
            sources.append({
                "company": meta.get("ticker"),
                "year": meta.get("year"),
                "excerpt": excerpt,
                "section": meta.get("section"),
                "path": meta.get("source_path"),
            })
        final_answer = "See sources"
        reasoning = "Returned most relevant excerpts to help answer the question."

    result = {
        "query": plan.original_query,
        "answer": final_answer,
        "reasoning": reasoning,
        "sub_queries": [sq.text for sq in plan.sub_queries],
        "sources": sources[:12],
    }
    return result
