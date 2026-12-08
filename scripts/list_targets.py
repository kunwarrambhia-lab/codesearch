import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codesearch.retrieval import load_chunks


def main():
    parser = argparse.ArgumentParser(description="List files and functions you can write queries about")
    parser.add_argument("--db", default="codesearch.db")
    args = parser.parse_args()

    files = defaultdict(lambda: {"names": [], "windows": 0})
    for file_path, start, end, kind, name, _ in load_chunks(args.db):
        path = file_path.replace("\\", "/")
        if kind == "window":
            files[path]["windows"] += 1
        else:
            files[path]["names"].append(f"{name} (line {start})")

    for path in sorted(files):
        info = files[path]
        print(path)
        if info["names"]:
            print("    " + ", ".join(info["names"]))
        if info["windows"]:
            print(f"    [{info['windows']} text chunks]")


if __name__ == "__main__":
    main()