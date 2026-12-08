import sqlite3
from pathlib import Path

from codesearch.bm25 import BM25
from codesearch.hybrid import limit_per_file, rrf_fuse
from codesearch.tokenizer import tokenize

CANDIDATES = 50  # how deep each search looks before fusing or capping per file


def load_chunks(db_path):
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT file_path, start_line, end_line, kind, name, text FROM chunks ORDER BY id"
    ).fetchall()
    conn.close()
    return rows


def searchable_text(row):
    file_path, _, _, kind, name, text = row
    # for functions and classes the name is a strong signal; for windows it is just "lines 1-40"
    name_part = name if kind != "window" else ""
    return f"{name_part} {file_path} {text}"


def is_doc(row):
    return row[0].lower().endswith(".md")


def drop_docs(rows):
    """Remove markdown files (README etc.) so only code can be returned."""
    return [r for r in rows if not is_doc(r)]


def build_bm25(rows):
    return BM25([tokenize(searchable_text(r)) for r in rows])


def build_searcher(mode, db_path, no_docs=False, max_per_file=None,
                   bm25_weight=1.0, vector_weight=1.0):
    """Return (rows, search) where search(query, k) -> [(row_index, score), ...].

    mode: "bm25", "vector" or "hybrid" (both, combined with Reciprocal Rank Fusion).
    max_per_file: if set, no file may fill more than this many result slots.
    """
    if mode not in ("bm25", "vector", "hybrid"):
        raise ValueError(f"unknown mode: {mode}")

    all_rows = load_chunks(db_path)
    if not all_rows:
        raise SystemExit("No chunks to search. Run scripts/index_repo.py first.")
    keep = [i for i, r in enumerate(all_rows) if not (no_docs and is_doc(r))]
    rows = [all_rows[i] for i in keep]

    bm25_search = vector_search = None
    if mode in ("bm25", "hybrid"):
        bm25 = build_bm25(rows)
        bm25_search = lambda query, n: bm25.search(tokenize(query), k=n)
    if mode in ("vector", "hybrid"):
        from codesearch.vector import VectorIndex, get_embedder, load_or_build_embeddings

        embedder = get_embedder()
        cache_dir = Path(db_path).resolve().parent
        vectors = load_or_build_embeddings(all_rows, embedder, cache_dir)  # always embeds ALL chunks
        index = VectorIndex(vectors[keep])
        vector_search = lambda query, n: index.search(embedder.encode([query])[0], k=n)

    if mode == "bm25":
        base = bm25_search
    elif mode == "vector":
        base = vector_search
    else:
        def base(query, n):
            return rrf_fuse(
                [bm25_search(query, CANDIDATES), vector_search(query, CANDIDATES)],
                weights=[bm25_weight, vector_weight],
                limit=n,
            )

    def search(query, k):
        if max_per_file is None:
            return base(query, k)
        pool = base(query, max(CANDIDATES, k))  # look deeper, then cap each file
        return limit_per_file(pool, rows, max_per_file)[:k]

    return rows, search