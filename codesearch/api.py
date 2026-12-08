import json
import os
import threading
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from codesearch.evaluation import norm
from codesearch.retrieval import build_searcher

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
SNIPPET_LINES = 12
SNIPPET_CHARS = 1200


def env_bool(name, default):
    return os.environ.get(name, "1" if default else "0").lower() in ("1", "true", "yes")


@dataclass
class Settings:
    """Every value can be overridden with an environment variable (CODESEARCH_...)."""
    db_path: str = os.environ.get("CODESEARCH_DB", str(ROOT / "codesearch.db"))
    mode: str = os.environ.get("CODESEARCH_MODE", "vector")
    no_docs: bool = env_bool("CODESEARCH_NO_DOCS", True)
    bm25_weight: float = float(os.environ.get("CODESEARCH_BM25_WEIGHT", "1.0"))
    vector_weight: float = float(os.environ.get("CODESEARCH_VECTOR_WEIGHT", "1.0"))
    weak_score: float = float(os.environ.get("CODESEARCH_WEAK_SCORE", "0.30"))
    repo_name: str = os.environ.get("CODESEARCH_REPO_NAME", "")
    repo_url: str = os.environ.get("CODESEARCH_REPO_URL", "")
    repo_license: str = os.environ.get("CODESEARCH_REPO_LICENSE", "")


class SearcherPool:
    """Builds each search setup once, then reuses it. One lock keeps the model safe to share."""

    def __init__(self, settings, factory=build_searcher):
        self.settings = settings
        self.factory = factory
        self._cache = {}
        self._lock = threading.Lock()

    def _get(self, mode, no_docs, max_per_file):
        key = (mode, no_docs, max_per_file)
        if key not in self._cache:
            s = self.settings
            self._cache[key] = self.factory(mode, s.db_path, no_docs, max_per_file,
                                            s.bm25_weight, s.vector_weight)
        return self._cache[key]

    def search(self, query, k, mode, no_docs, max_per_file):
        with self._lock:
            rows, search = self._get(mode, no_docs, max_per_file)
            return rows, search(query, k)

    def info(self):
        with self._lock:
            rows, _ = self._get(self.settings.mode, self.settings.no_docs, None)
            return len(rows), len({r[0] for r in rows})


def format_results(rows, results, mode, weak_score):
    out = []
    for rank, (idx, score) in enumerate(results, start=1):
        file_path, start, end, kind, name, text = rows[idx]
        lines = text.splitlines()
        snippet = "\n".join(lines[:SNIPPET_LINES])[:SNIPPET_CHARS]
        out.append({
            "rank": rank,
            "score": round(score, 4),
            "file": norm(file_path),
            "start_line": start,
            "end_line": end,
            "kind": kind,
            "name": None if kind == "window" else name,
            "snippet": snippet,
            "truncated": len(lines) > SNIPPET_LINES or len("\n".join(lines)) > SNIPPET_CHARS,
            # cosine scores only mean something in vector mode, so only flag there
            "weak": mode == "vector" and score < weak_score,
        })
    return out


def load_examples(limit=6):
    """Clickable example searches. Reads the file named by CODESEARCH_EXAMPLES,
    or eval/queries.json if that is not set. Returns [] if the file is missing or broken."""
    path = Path(os.environ.get("CODESEARCH_EXAMPLES") or ROOT / "eval" / "queries.json")
    try:
        queries = json.loads(path.read_text(encoding="utf-8-sig"))
        return [q["query"] for q in queries[:limit]]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def create_app(pool=None, settings=None, warm=True):
    settings = settings or Settings()
    own_pool = pool is None
    pool = pool or SearcherPool(settings)

    @asynccontextmanager
    async def lifespan(app):
        if warm and own_pool:
            if not Path(settings.db_path).exists():
                raise RuntimeError(f"Database not found: {settings.db_path}. Run scripts/index_repo.py first.")
            pool.info()  # loads the model and the default index once, at startup
        yield

    app = FastAPI(title="CodeSearch", lifespan=lifespan)

    @app.get("/health")
    def health():
        return {"status": "ok", "mode": settings.mode}

    @app.get("/info")
    def info():
        chunks, files = pool.info()
        return {
            "repo_name": settings.repo_name,
            "repo_url": settings.repo_url,
            "repo_license": settings.repo_license,
            "default_mode": settings.mode,
            "no_docs": settings.no_docs,
            "weak_score": settings.weak_score,
            "chunks": chunks,
            "files": files,
            "examples": load_examples(),
        }

    @app.get("/search")
    def search(
        q: str = Query(..., min_length=1, max_length=300),
        k: int = Query(5, ge=1, le=20),
        mode: str = Query(settings.mode, pattern="^(bm25|vector|hybrid)$"),
        no_docs: bool = Query(settings.no_docs),
        max_per_file: int | None = Query(None, ge=1, le=10),
    ):
        if not q.strip():
            raise HTTPException(status_code=422, detail="Query must not be blank.")
        t0 = time.perf_counter()
        rows, results = pool.search(q.strip(), k, mode, no_docs, max_per_file)
        return {
            "query": q.strip(),
            "mode": mode,
            "took_ms": round((time.perf_counter() - t0) * 1000, 1),
            "results": format_results(rows, results, mode, settings.weak_score),
        }

    @app.get("/")
    def home():
        page = WEB_DIR / "index.html"
        if not page.exists():
            raise HTTPException(status_code=404, detail="web/index.html is missing")
        # no-cache: the browser may keep a copy but must ask the server if it changed first
        return FileResponse(page, headers={"Cache-Control": "no-cache"})

    return app


app = create_app()