"""Index a project and pre-compute its embeddings.

Used at Docker build time (so the container starts fast) and handy locally too:
    python scripts/prepare_index.py path/to/project --db data/codesearch.db
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codesearch.chunker import chunk_file
from codesearch.ingest import iter_source_files
from codesearch.store import connect, insert_chunks, reset


def main():
    parser = argparse.ArgumentParser(description="Index a project and cache its embeddings")
    parser.add_argument("repo", help="folder to index")
    parser.add_argument("--db", default="codesearch.db")
    parser.add_argument("--skip-embeddings", action="store_true", help="only build the chunk database")
    args = parser.parse_args()

    root = Path(args.repo).resolve()
    if not root.is_dir():
        sys.exit(f"Error: '{root}' is not a folder. Check the path.")

    db_path = Path(args.db).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    chunks, file_count = [], 0
    for path in iter_source_files(root):
        file_count += 1
        chunks.extend(chunk_file(path, root))
    if not chunks:
        sys.exit(f"Error: no code files found under '{root}'. Is this the right folder?")

    conn = connect(str(db_path))
    reset(conn)
    insert_chunks(conn, chunks)
    conn.close()
    kinds = Counter(c.kind for c in chunks)
    print(f"Indexed {file_count} files -> {len(chunks)} chunks {dict(kinds)}")

    if args.skip_embeddings:
        return
    from codesearch.retrieval import load_chunks
    from codesearch.vector import get_embedder, load_or_build_embeddings

    rows = load_chunks(str(db_path))
    load_or_build_embeddings(rows, get_embedder(), db_path.parent)
    print(f"Embeddings cached next to {db_path.name}")


if __name__ == "__main__":
    main()