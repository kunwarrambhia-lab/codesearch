from codesearch.hybrid import limit_per_file, rrf_fuse


def test_chunk_found_by_both_searches_wins():
    bm25 = [(1, 9.0), (2, 8.0), (3, 7.0)]
    vector = [(3, 0.9), (4, 0.8), (1, 0.7)]
    fused = rrf_fuse([bm25, vector])
    assert fused[0][0] in (1, 3)          # both of these appear in both lists
    assert {fused[0][0], fused[1][0]} == {1, 3}


def test_weights_shift_the_winner():
    bm25 = [(1, 9.0)]
    vector = [(2, 0.9)]
    assert rrf_fuse([bm25, vector], weights=[1.0, 3.0])[0][0] == 2
    assert rrf_fuse([bm25, vector], weights=[3.0, 1.0])[0][0] == 1


def test_limit_is_respected():
    ranking = [(i, 1.0) for i in range(10)]
    assert len(rrf_fuse([ranking], limit=3)) == 3


def test_per_file_cap_keeps_order_and_limits_each_file():
    rows = [("a.py",), ("a.py",), ("a.py",), ("b.py",)]
    results = [(0, 3.0), (1, 2.5), (2, 2.0), (3, 1.0)]
    kept = limit_per_file(results, rows, max_per_file=2)
    assert [idx for idx, _ in kept] == [0, 1, 3]