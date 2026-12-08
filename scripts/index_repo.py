import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codesearch.ingest import iter_source_files
from codesearch.chunker import chunk_file
from codesearch.store import connect, reset, insert_chunks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", help="path to the repo to index")
    parser.add_argument("--db", default="codesearch.db")
    args = parser.parse_args()

    root = Path(args.repo).resolve()
    conn = connect(args.db)
    reset(conn)

    all_chunks, file_count = [], 0
    for path in iter_source_files(root):
        file_count += 1
        all_chunks.extend(chunk_file(path, root))

    insert_chunks(conn, all_chunks)
    kinds = Counter(c.kind for c in all_chunks)
    print(f"Indexed {file_count} files -> {len(all_chunks)} chunks {dict(kinds)}")


if __name__ == "__main__":
    main()
