import statistics
import time


def norm(path):
    return path.replace("\\", "/")


def run_eval(rows, search, queries, k=5, depth=10):
    """Run every query and return Recall@k, MRR@depth, latency and per-query details."""
    hits, rr_total, latencies, details = 0, 0.0, [], []
    for q in queries:
        wanted = q["file"] if isinstance(q["file"], list) else [q["file"]]
        wanted = {norm(f) for f in wanted}

        t0 = time.perf_counter()
        results = search(q["query"], depth)
        latencies.append((time.perf_counter() - t0) * 1000)

        rank = next((pos for pos, (idx, _) in enumerate(results, 1)
                     if norm(rows[idx][0]) in wanted), None)
        if rank is not None and rank <= k:
            hits += 1
        rr_total += 1 / rank if rank else 0.0

        top = norm(rows[results[0][0]][0]) if results else "(no results)"
        top_score = results[0][1] if results else 0.0
        details.append((rank, q["query"], top, top_score))

    n = len(queries)
    return {
        "n": n,
        "hits": hits,
        "recall": hits / n,
        "mrr": rr_total / n,
        "median_ms": statistics.median(latencies),
        "details": details,
    }