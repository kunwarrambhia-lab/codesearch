from codesearch.evaluation import run_eval

ROWS = [("src/a.py",), ("src/b.py",), ("src/c.py",)]


def fake_search(query, k):
    # always returns chunks 0, 1, 2 in that order
    return [(0, 3.0), (1, 2.0), (2, 1.0)][:k]


def test_recall_and_mrr_are_computed_correctly():
    queries = [
        {"query": "q1", "file": "src/a.py"},     # rank 1 -> rr 1.0
        {"query": "q2", "file": "src\\b.py"},    # rank 2 -> rr 0.5, windows slashes accepted
        {"query": "q3", "file": "src/zzz.py"},   # miss  -> rr 0
    ]
    result = run_eval(ROWS, fake_search, queries, k=5)
    assert result["hits"] == 2
    assert abs(result["recall"] - 2 / 3) < 1e-9
    assert abs(result["mrr"] - (1.0 + 0.5 + 0.0) / 3) < 1e-9


def test_k_limits_what_counts_as_a_hit():
    queries = [{"query": "q", "file": "src/c.py"}]  # found at rank 3
    assert run_eval(ROWS, fake_search, queries, k=2)["hits"] == 0
    assert run_eval(ROWS, fake_search, queries, k=3)["hits"] == 1


def test_multiple_correct_files_any_counts():
    queries = [{"query": "q", "file": ["src/zzz.py", "src/b.py"]}]
    assert run_eval(ROWS, fake_search, queries)["details"][0][0] == 2