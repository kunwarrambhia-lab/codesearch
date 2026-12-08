from collections import defaultdict


def rrf_fuse(rankings, weights=None, k=60, limit=10):
    """Reciprocal Rank Fusion.

    rankings: a list of ranked result lists, each [(row_index, score), ...] best first.
    A chunk earns weight / (k + rank) from every list it appears in, so chunks that
    BOTH searches like rise to the top. Only ranks are used, never raw scores, which
    matters because BM25 and cosine scores are on completely different scales.
    """
    weights = weights or [1.0] * len(rankings)
    scores = defaultdict(float)
    for ranking, weight in zip(rankings, weights):
        for rank, (idx, _) in enumerate(ranking, start=1):
            scores[idx] += weight / (k + rank)
    fused = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return fused[:limit]


def limit_per_file(results, rows, max_per_file):
    """Keep at most max_per_file chunks from any one file, preserving order."""
    counts, kept = defaultdict(int), []
    for idx, score in results:
        path = rows[idx][0]
        if counts[path] < max_per_file:
            counts[path] += 1
            kept.append((idx, score))
    return kept