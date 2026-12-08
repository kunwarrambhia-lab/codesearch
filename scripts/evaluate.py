import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codesearch.evaluation import run_eval
from codesearch.retrieval import build_searcher

MRR_DEPTH = 10  # MRR looks this far down the ranking


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("queries", help="JSON file: [{'query': ..., 'file': ...}, ...]")
    parser.add_argument("--db", default="codesearch.db")
    parser.add_argument("-k", type=int, default=5)
    parser.add_argument("--mode", choices=["bm25", "vector", "hybrid"], default="hybrid")
    parser.add_argument("--no-docs", action="store_true")
    parser.add_argument("--max-per-file", type=int, default=None)
    parser.add_argument("--bm25-weight", type=float, default=1.0)
    parser.add_argument("--vector-weight", type=float, default=1.0)
    args = parser.parse_args()

    rows, search = build_searcher(args.mode, args.db, args.no_docs, args.max_per_file,
                                  args.bm25_weight, args.vector_weight)
    queries = json.loads(Path(args.queries).read_text(encoding="utf-8"))
    result = run_eval(rows, search, queries, k=args.k, depth=MRR_DEPTH)

    for rank, query, top, top_score in result["details"]:
        status = f"rank {rank}" if rank else "MISS"
        print(f"{status:8} | {query[:55]:55} | top score {top_score:6.3f} | top1: {top}")

    label = args.mode + (" + code only" if args.no_docs else "")
    if args.max_per_file:
        label += f" + max {args.max_per_file}/file"
    print(f"\nsetup: {label}")
    print(f"queries: {result['n']}")
    print(f"Recall@{args.k}: {result['recall']:.2f}   ({result['hits']}/{result['n']})")
    print(f"MRR@{MRR_DEPTH}:    {result['mrr']:.3f}")
    print(f"median query latency: {result['median_ms']:.2f} ms")


if __name__ == "__main__":
    main()