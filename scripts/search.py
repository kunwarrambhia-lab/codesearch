import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codesearch.retrieval import build_searcher


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--db", default="codesearch.db")
    parser.add_argument("-k", type=int, default=5)
    parser.add_argument("--mode", choices=["bm25", "vector", "hybrid"], default="hybrid")
    parser.add_argument("--no-docs", action="store_true", help="exclude .md files from results")
    parser.add_argument("--max-per-file", type=int, default=None, help="cap results per file")
    args = parser.parse_args()

    t0 = time.perf_counter()
    rows, search = build_searcher(args.mode, args.db, args.no_docs, args.max_per_file)
    t1 = time.perf_counter()
    results = search(args.query, args.k)
    t2 = time.perf_counter()

    if not results:
        print("No matches.")
    for rank, (idx, score) in enumerate(results, start=1):
        file_path, start, end, kind, name, text = rows[idx]
        print(f"\n#{rank}  score={score:.3f}  {file_path}:{start}-{end}  [{kind}] {name}")
        for line in text.splitlines()[:3]:
            print(f"    {line[:100]}")

    print(f"\nmode: {args.mode} | setup: {(t1 - t0) * 1000:.0f} ms | query: {(t2 - t1) * 1000:.1f} ms | chunks: {len(rows)}")


if __name__ == "__main__":
    main()