import ast
from dataclasses import dataclass
from pathlib import Path

BIG_CLASS_LINES = 60  # classes longer than this are split into one chunk per method


@dataclass
class Chunk:
    file_path: str
    start_line: int
    end_line: int
    kind: str   # "function", "class", "method", or "window"
    name: str
    text: str


def chunk_windows(source, file_path, size=40, overlap=10):
    lines = source.splitlines()
    step = size - overlap
    chunks = []
    for start in range(0, len(lines), step):
        window = lines[start:start + size]
        if not "".join(window).strip():
            continue
        end = start + len(window)
        chunks.append(Chunk(file_path, start + 1, end, "window",
                            f"lines {start + 1}-{end}", "\n".join(window)))
        if start + size >= len(lines):
            break
    return chunks


def _span(node):
    """First and last line of a function or class, including its decorators."""
    start = min([node.lineno] + [d.lineno for d in node.decorator_list])
    return start, node.end_lineno


def _chunk_class(node, lines, file_path):
    start, end = _span(node)
    whole = Chunk(file_path, start, end, "class", node.name, "\n".join(lines[start - 1:end]))
    if end - start + 1 <= BIG_CLASS_LINES:
        return [whole]

    methods = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if not methods:
        return [whole]  # a long class with no methods (just attributes): keep it together

    # everything before the first method: the class line, docstring and attributes
    header_end = min(_span(m)[0] for m in methods) - 1
    chunks = [Chunk(file_path, start, header_end, "class", node.name,
                    "\n".join(lines[start - 1:header_end]))]
    for method in methods:
        m_start, m_end = _span(method)
        chunks.append(Chunk(file_path, m_start, m_end, "method", f"{node.name}.{method.name}",
                            "\n".join(lines[m_start - 1:m_end])))
    return chunks


def chunk_python(source, file_path):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return chunk_windows(source, file_path)  # fall back if file won't parse

    lines = source.splitlines()
    chunks = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            chunks.extend(_chunk_class(node, lines, file_path))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start, end = _span(node)
            chunks.append(Chunk(file_path, start, end, "function", node.name,
                                "\n".join(lines[start - 1:end])))
    return chunks or chunk_windows(source, file_path)


def chunk_file(path, root):
    source = Path(path).read_text(encoding="utf-8", errors="ignore")
    rel = str(Path(path).relative_to(root))
    if str(path).endswith(".py"):
        return chunk_python(source, rel)
    return chunk_windows(source, rel)