
import json, os
from rag_agent.downloader import download_all
from rag_agent.build_index import build
from rag_agent.query_engine import answer_query

SAMPLE_QUERIES = [
    "What was NVIDIA's total revenue in fiscal year 2024?",
    "What percentage of Google's 2023 revenue came from advertising?",
    "How much did Microsoft's cloud revenue grow from 2022 to 2023?",
    "Which of the three companies had the highest gross margin in 2023?",
    "Compare the R&D spending as a percentage of revenue across all three companies in 2023",
    "How did each company's operating margin change from 2022 to 2024?",
    "What are the main AI risks mentioned by each company and how do they differ?"
]

def ensure_built():
    # Download if needed; then index if needed
    print("[demo] Ensuring filings are downloaded...")
    download_all(force=False)
    if not (os.path.exists('data/index/faiss.index') and os.path.exists('data/index/meta.json')):
        print("[demo] Building index...")
        build()
    else:
        print("[demo] Using existing index.")

def run():
    ensure_built()
    outputs = []
    for q in SAMPLE_QUERIES:
        print(f"\n[Q] {q}")
        ans = answer_query(q)
        print(json.dumps(ans, indent=2))
        outputs.append(ans)
    with open("data/sample_outputs.json", "w") as f:
        json.dump(outputs, f, indent=2)
    print("\n[demo] Saved outputs to data/sample_outputs.json")

if __name__ == "__main__":
    run()
