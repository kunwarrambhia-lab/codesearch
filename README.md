# CodeSearch

CodeSearch lets you search a codebase by describing what the code does, for example *"sign the session data into a cookie"*. I built it to see how much better meaning-based search (sentence embeddings) is than plain keyword search (BM25) for finding code, and to measure the answer instead of guessing.

## What it does

- **Indexes a project.** Python files are split at function, class and method boundaries using the `ast` module. Other files are split into overlapping 40-line windows.
- **Searches three ways.** Keywords (BM25, implemented from scratch), meaning (MiniLM sentence embeddings with exact cosine search), and a hybrid of the two using Reciprocal Rank Fusion.
- **Measures itself.** `scripts/evaluate.py` reports Recall@5 and MRR on a labelled query set, and `scripts/sweep.py` compares every setup in one table.
- **Ships with an API and a web page.** A FastAPI backend and a small interface with syntax-highlighted results, line numbers and a "weak match" hint.

```mermaid
flowchart LR
    R[Project source] --> C[Chunker: AST and sliding windows]
    C --> DB[(SQLite chunks)]
    DB --> B[BM25 index]
    DB --> E[Embeddings, cached]
    Q[Query] --> B
    Q --> E
    B --> F[Optional rank fusion]
    E --> F
    F --> API[FastAPI /search]
    API --> UI[Web page]
```

## Results

I evaluated on **20 labelled queries** over a small FastAPI + Next.js project of mine (27 files, 144 chunks; 135 chunks when documentation files are excluded). Each query has one correct file (a few accept two). The queries describe what the code does and avoid copying function names, so they test "plain English to code" search. "Code only" means Markdown files are excluded from the results.

| Method | Files searched | Recall@5 | MRR@10 |
|---|---|---|---|
| BM25 | all | 0.50 | 0.330 |
| BM25 | code only | 0.60 | 0.442 |
| Embeddings (MiniLM) | all | 0.80 | 0.661 |
| Embeddings (MiniLM) | code only | 0.80 | 0.668 |
| Hybrid (equal weights) | all | 0.65 | 0.436 |
| Hybrid (equal weights) | code only | 0.65 | 0.532 |

**What I found**

- **Embeddings beat keywords on this set.** Recall@5 rose from 0.60 to 0.80 and MRR from 0.442 to 0.668 (code only). Most of the queries BM25 missed were vocabulary mismatches, such as "top navigation bar" versus a component named `Navbar`.
- **Hybrid search did not help.** Equal-weight Reciprocal Rank Fusion scored below embeddings alone (0.65 vs 0.80). BM25 was the weaker retriever here, and equal weights let its wrong picks pull good results down.
- **Documentation competed with code.** Excluding Markdown files raised BM25's Recall@5 from 0.50 to 0.60. This is a trade-off, because for a question like "how do I run this?" the README is the right answer.
- **A per-file cap changed results by at most one query.** Limiting each file to two results moved Recall@5 by at most one query out of 20, which is within noise, so I don't claim it as an improvement.
- **Speed.** BM25 answers in well under a millisecond. Embedding search takes roughly 17-24 ms per query on a CPU, almost all of it spent embedding the query.
- **A failure worth noting.** A three-line function with no docstring (`create_embedding`) ranked 26th of 135 for "convert text into a vector of numbers". Short, undocumented code is hard to find by description.

**Caveats**

- 20 queries on one small project is a small sample. Each query is worth 5 percentage points, so differences of one query are not meaningful.
- Because the queries avoid copying identifiers, the set favours semantic search. Exact-name lookups, where BM25 should do better, have not been evaluated yet.
- The "weak match" threshold (0.30) was chosen by looking at the same 20 queries. It is only a hint in the interface, and it never hides a result.

## Run it locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate

# CPU-only PyTorch is much smaller than the default build
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# index a project and cache its embeddings (use any folder of source code)
python scripts/prepare_index.py path/to/some/project/src

# search from the command line
python scripts/search.py "where are errors handled" --mode vector

# or start the web app, then open http://127.0.0.1:8000
python -m uvicorn codesearch.api:app --port 8000
```

The first run downloads the embedding model (about 90 MB).

Settings are environment variables: `CODESEARCH_DB`, `CODESEARCH_MODE` (`vector`, `bm25` or `hybrid`), `CODESEARCH_NO_DOCS`, `CODESEARCH_WEAK_SCORE`, `CODESEARCH_REPO_NAME`, `CODESEARCH_REPO_URL`, `CODESEARCH_REPO_LICENSE` and `CODESEARCH_EXAMPLES` (a JSON file whose queries become the clickable examples on the page).

## Docker

```bash
docker build -t codesearch .
docker run -p 7860:7860 codesearch
# open http://localhost:7860
```

The image indexes the project named by the `DEMO_REPO` build argument (Flask by default) and pre-computes its embeddings while building, so the container starts quickly. To index something else:

```bash
docker build -t codesearch \
  --build-arg DEMO_NAME=Requests --build-arg DEMO_REPO=https://github.com/psf/requests \
  --build-arg DEMO_SUBDIR=src/requests --build-arg DEMO_LICENSE=Apache-2.0 .
```

Also point `CODESEARCH_EXAMPLES` at a query file for that project, or the example chips on the page will be empty.

## Evaluate

```bash
python scripts/check_queries.py eval/queries.json     # catches typos and queries that copy names
python scripts/evaluate.py eval/queries.json --mode vector --no-docs
python scripts/sweep.py eval/queries.json             # every setup in one table
python scripts/explain.py "your query" path/of/the/right/file.py   # why did it miss?
```

A query file is a list like `[{"query": "load secrets from the environment file", "file": "backend/config.py"}]`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

The tests don't need PyTorch, so they run quickly in CI.

## Limitations and next steps

- Only top-level classes and functions are indexed from Python files. Nested classes and module-level code are skipped.
- Large classes are split into one chunk per method, but very long functions stay as one chunk.
- JavaScript and TypeScript files use plain line windows, which mix unrelated code. A language-aware chunker is the obvious next step.
- The embedding model reads about 256 tokens per chunk, so the tail of a long chunk is ignored.
- Search is exact (every chunk is compared with the query). That is fine for thousands of chunks but not for millions.
- Requests share one lock, which is fine for a demo but not for heavy traffic.
