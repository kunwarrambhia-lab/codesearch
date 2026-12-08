import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "project_snapshot.txt"

SKIP_DIRS = {".venv", "venv", "__pycache__", ".git", ".pytest_cache", "node_modules", ".idea", ".vscode"}
INCLUDE_EXTS = {".py", ".md", ".json", ".txt"}
SKIP_NAMES = {"project_snapshot.txt", "embeddings_meta.json", "00_custom_instructions.txt"}
MAX_FILE_BYTES = 100_000  # a source file bigger than this is probably not what you meant to include


def read_text(path):
    # PowerShell's Out-File can save UTF-16, so try that too
    for encoding in ("utf-8", "utf-16"):
        try:
            return path.read_text(encoding=encoding)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return None


def collect_files():
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if not path.is_file() or path.suffix not in INCLUDE_EXTS or path.name in SKIP_NAMES:
            continue
        if path.stat().st_size > MAX_FILE_BYTES:
            print(f"skipped (too big): {rel}")
            continue
        yield rel, path


def main():
    parts, count = [], 0
    for rel, path in collect_files():
        text = read_text(path)
        if text is None:
            print(f"skipped (unreadable): {rel}")
            continue
        parts.append(f"\n===== FILE: {rel.as_posix()} =====\n{text.strip()}\n")
        count += 1

    header = "CodeSearch project snapshot. Each file starts with a '===== FILE: path =====' line.\n"
    OUTPUT.write_text(header + "".join(parts), encoding="utf-8")
    size = OUTPUT.stat().st_size
    print(f"Wrote {OUTPUT.name}: {count} files, {size / 1024:.0f} KB, roughly {size // 4:,} tokens")


if __name__ == "__main__":
    main()