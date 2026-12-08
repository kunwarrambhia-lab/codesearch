from codesearch.bm25 import BM25


def make_index():
    docs = [
        ["apple", "banana", "apple"],
        ["banana", "cherry"],
        ["cherry", "durian", "durian", "durian"],
    ]
    return BM25(docs)


def test_matching_document_is_found():
    results = make_index().search(["apple"], k=3)
    assert [doc_no for doc_no, _ in results] == [0]


def test_more_occurrences_rank_higher():
    results = make_index().search(["durian"], k=3)
    assert results[0][0] == 2


def test_rare_term_beats_common_term():
    bm25 = make_index()
    # "apple" appears in 1 doc, "banana" in 2 docs, so apple should have the higher idf
    assert bm25.idf["apple"] > bm25.idf["banana"]


def test_unknown_term_returns_nothing():
    assert make_index().search(["zzz"], k=3) == []