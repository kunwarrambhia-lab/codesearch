from pathlib import Path

SKIP_DIRS = {
    # version control and editors
    ".git", ".idea", ".vscode",
    # dependencies
    "node_modules", "venv", ".venv", "env", "site-packages", "vendor",
    # build output and caches
    "dist", "build", "out", "target", ".next", ".nuxt", ".turbo",
    ".cache", "__pycache__", "coverage", ".pytest_cache",
}
CODE_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".cpp",
             ".h", ".go", ".rs", ".md"}
MAX_FILE_BYTES = 500_000      # skip huge files
MAX_AVG_LINE_LEN = 200        # minified or bundled code has very long lines


def looks_generated(path):
    """Detect minified or bundled files by their average line length."""
    if path.name.endswith((".min.js", ".bundle.js", ".map")):
        return True
    text = path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    if not lines:
        return False
    return len(text) / len(lines) > MAX_AVG_LINE_LEN


def iter_source_files(root):
    root = Path(root)
    for path in root.rglob("*"):
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if not path.is_file() or path.suffix not in CODE_EXTS:
            continue
        if path.stat().st_size > MAX_FILE_BYTES:
            continue
        if looks_generated(path):
            continue
        yield path