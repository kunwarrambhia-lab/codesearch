import argparse
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codesearch.evaluation import run_eval
from codesearch.retrieval import build_searcher


def main():
    parser = argparse.ArgumentParser(description="Compare every search setup on one query file")
    parser.add_argument("queries")
    parser.add_argument("--db", default="codesearch.db")
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args()

    queries = json.loads(Path(args.queries).read_text(encoding="utf-8"))
    print(f"{'mode':7} | {'files':9} | {'per-file cap':12} | Recall@{args.k} | MRR@10 | median ms")
    print("-" * 68)
    for mode, no_docs, cap in itertools.product(("bm25", "vector", "hybrid"), (False, True), (None, 2)):
        rows, search = build_searcher(mode, args.db, no_docs, cap)
        r = run_eval(rows, search, queries, k=args.k)
        print(f"{mode:7} | {'code only' if no_docs else 'all':9} | {('max ' + str(cap)) if cap else 'none':12} | "
              f"{r['recall']:8.2f} | {r['mrr']:6.3f} | {r['median_ms']:.2f}")


if __name__ == "__main__":
    main()