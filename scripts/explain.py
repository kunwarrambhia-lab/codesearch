import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codesearch.evaluation import norm
from codesearch.retrieval import build_searcher


def main():
    parser = argparse.ArgumentParser(description="Where does the correct file rank for a query?")
    parser.add_argument("query")
    parser.add_argument("file", help="the file that should be found, e.g. backend/services/embeddings.py")
    parser.add_argument("--db", default="codesearch.db")
    parser.add_argument("--no-docs", action="store_true")
    args = parser.parse_args()

    target = norm(args.file)
    print(f'query: "{args.query}"\ntarget: {target}\n')

    for mode in ("bm25", "vector", "hybrid"):
        rows, search = build_searcher(mode, args.db, args.no_docs)
        results = search(args.query, len(rows))
        found = next(((pos, idx, score) for pos, (idx, score) in enumerate(results, 1)
                      if norm(rows[idx][0]) == target), None)
        top_score = results[0][1] if results else 0.0
        if found is None:
            print(f"{mode:7} target not in results (top score {top_score:.3f})")
            continue
        pos, idx, score = found
        _, start, end, kind, name, text = rows[idx]
        print(f"{mode:7} best chunk of target is rank {pos} of {len(results)}, score {score:.3f} "
              f"(top score {top_score:.3f})  [{kind}] {name} lines {start}-{end}")

    # show what the model actually read for the target's chunks
    all_rows, _ = build_searcher("bm25", args.db, args.no_docs)
    chunks = [r for r in all_rows if norm(r[0]) == target]
    print(f"\n{target} has {len(chunks)} chunk(s). First one, as the search engine sees it:\n")
    if chunks:
        print("\n".join(chunks[0][5].splitlines()[:15]))
    else:
        print("(no chunks: check the path spelling against scripts/list_targets.py)")


if __name__ == "__main__":
    main()