# CodeSearch: Project Plan

## Goal
A semantic code search engine. Ask a question in plain English ("where is the auth token refreshed?") and get ranked code results with file path and line numbers.

Built to be a strong internship portfolio project: AI/ML-flavored, measurable, deployed, finished in about a week.

## What makes it stand out
- Hybrid retrieval: keyword search (BM25) + vector search (embeddings), combined.
- A real evaluation: Recall@5 and MRR on a hand-checked query set, compared across keyword-only, vector-only and hybrid.
- Latency numbers (e.g. p95 query time).
- A live demo link, a Dockerfile, and a strong README with a benchmark table.

## Architecture
1. Ingest: walk a repo, skip junk (node_modules, .git, build), keep code files.
2. Chunk: Python files are split by AST at function and class boundaries; other files use a sliding window (40 lines, 10 overlap).
3. Store: chunks and metadata in SQLite (file_path, start_line, end_line, kind, name, text).
4. Index: BM25 keyword index; embedding vectors with a vector index (FAISS or a self-written cosine search).
5. Rank: hybrid score combining BM25 and vector results.
6. Serve: FastAPI backend plus a small web UI or CLI.
7. Evaluate: script that reports Recall@5, MRR and latency.

## 7-Day Plan
- Day 1: project setup, ingestion, chunking, SQLite store.
- Day 2: BM25 keyword index and a basic search function.
- Day 3: finish keyword search, add tests, tokenization for code (split camelCase and snake_case).
- Day 4: embeddings and vector search.
- Day 5: hybrid ranking and the evaluation script (30-50 queries with known correct files).
- Day 6: FastAPI backend and a simple UI or CLI.
- Day 7: Dockerize, README with benchmark charts, deploy (Hugging Face Spaces, Render or Railway).

## Stretch goals (only if time allows)
1. Cross-encoder reranker on the top 20 hybrid results (priority stretch).
2. LLM answer layer: send top chunks to an LLM and answer questions with file and line citations.
3. Compare two embedding models (a small general one vs a code-specific one) and report the difference.
4. Use an LLM to draft the eval queries, then verify by hand.

## Known limitations (mention in README under "Future work")
- Top-level Python code outside functions and classes is not chunked by the AST chunker.
- Very large functions become very large chunks.
- Non-Python files use simple line windows.

## Resume bullet template (fill in real numbers)
"Built CodeSearch, a hybrid semantic code search engine (BM25 + embeddings) over [N]-line repos; hybrid retrieval reached [X]% Recall@5 vs [Y]% for BM25 alone, with p95 query latency of [Z] ms. Python, SQLite, FastAPI, Docker."

## README checklist
- [ ] One-paragraph description and a demo GIF
- [ ] Live demo link
- [ ] Architecture diagram
- [ ] Benchmark table (keyword vs vector vs hybrid)
- [ ] How to run locally and with Docker
- [ ] Design decisions and trade-offs
- [ ] Limitations and future work

## Status log
- Day 1: code files written (ingest, chunker, store, index script). Not yet run on a real repo.
