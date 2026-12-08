import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codesearch.retrieval import load_chunks
from codesearch.tokenizer import tokenize, split_identifier


def norm(path):
    return path.replace("\\", "/")


def main():
    parser = argparse.ArgumentParser(description="Sanity-check an evaluation query file")
    parser.add_argument("queries")
    parser.add_argument("--db", default="codesearch.db")
    args = parser.parse_args()

    try:
        queries = json.loads(Path(args.queries).read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        sys.exit(f"Invalid JSON: {err}\nCheck commas, double quotes, and that the last item has no trailing comma.")

    # what names and words each file contains
    names_by_file, stems = {}, {}
    for file_path, _, _, kind, name, _ in load_chunks(args.db):
        path = norm(file_path)
        names_by_file.setdefault(path, set())
        if kind != "window":
            names_by_file[path].add(name)
        stems[path] = Path(path).stem

    problems, seen = 0, set()
    for i, q in enumerate(queries, start=1):
        text = q.get("query", "").strip()
        wanted = q.get("file")
        wanted = wanted if isinstance(wanted, list) else [wanted]
        label = f"#{i} \"{text[:50]}\""

        if not text or not wanted or wanted == [None]:
            print(f"ERROR   {label}: needs both 'query' and 'file'")
            problems += 1
            continue
        if text.lower() in seen:
            print(f"WARN    {label}: duplicate query")
            problems += 1
        seen.add(text.lower())

        for f in wanted:
            f = norm(f)
            if f not in names_by_file:
                print(f"ERROR   {label}: file '{f}' is not in the index (typo? use forward slashes)")
                problems += 1
                continue
            idents = {n.lower() for n in names_by_file[f]} | {stems[f].lower()}
            words = {w for n in names_by_file[f] | {stems[f]} for w in split_identifier(n)}
            q_tokens = set(tokenize(text))
            copied = q_tokens & idents
            shared = (q_tokens & words) - copied
            if copied:
                print(f"LEAK    {label}: uses the name {sorted(copied)} from {f}. Rephrase it.")
                problems += 1
            elif len(shared) >= 2:
                print(f"NOTE    {label}: shares words {sorted(shared)} with names in {f} (fine if natural, easy for keyword search)")

    print(f"\n{len(queries)} queries checked, {problems} problem(s).")


if __name__ == "__main__":
    main()