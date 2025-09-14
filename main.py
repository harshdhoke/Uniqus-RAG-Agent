
import argparse, json, os
from rag_agent.downloader import download_all
from rag_agent.build_index import build
from rag_agent.query_engine import answer_query

def main():
    ap = argparse.ArgumentParser(description="Financial Q&A RAG with Agent Capabilities")
    ap.add_argument("--build", action="store_true", help="Download filings and build the index (one-time)" )
    ap.add_argument("--force", action="store_true", help="Force re-download of filings" )
    ap.add_argument("--ask", type=str, help="Ask a question (returns JSON)" )
    args = ap.parse_args()

    if args.build:
        print("[step] Downloading 10-Ks (2022–2024) ...")
        download_all(force=args.force)
        print("[step] Building index ...")
        stats = build()
        print(json.dumps({"status":"ok","index_stats":stats}, indent=2))

    if args.ask:
        res = answer_query(args.ask)
        print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
