import numpy as np

from codesearch.vector import VectorIndex, embedding_text, fingerprint, load_or_build_embeddings


class FakeEmbedder:
    model_name = "fake-model"

    def __init__(self):
        self.calls = 0

    def encode(self, texts, batch_size=32):
        self.calls += 1
        return np.array([[len(t), 1.0] for t in texts], dtype="float32")


ROW_A = ("a.py", 1, 5, "function", "load_config", "def load_config(): pass")
ROW_B = ("b.md", 1, 5, "window", "lines 1-5", "readme text")


def test_nearest_vector_is_ranked_first():
    index = VectorIndex([[1, 0], [0, 1], [0.7, 0.7]])
    results = index.search(np.array([0.0, 1.0], dtype="float32"), k=2)
    assert results[0][0] == 1
    assert len(results) == 2


def test_k_larger_than_index_is_safe():
    index = VectorIndex([[1, 0], [0, 1]])
    assert len(index.search(np.array([1.0, 0.0], dtype="float32"), k=10)) == 2


def test_embedding_text_has_name_for_functions_but_not_windows():
    assert "function load_config in a.py" in embedding_text(ROW_A)
    assert "lines 1-5" not in embedding_text(ROW_B)


def test_fingerprint_changes_when_text_or_model_changes():
    base = fingerprint(["x", "y"], "m")
    assert base == fingerprint(["x", "y"], "m")
    assert base != fingerprint(["x", "z"], "m")
    assert base != fingerprint(["x", "y"], "other")


def test_cache_is_reused_then_rebuilt_when_chunks_change(tmp_path):
    embedder = FakeEmbedder()
    load_or_build_embeddings([ROW_A, ROW_B], embedder, tmp_path)
    load_or_build_embeddings([ROW_A, ROW_B], embedder, tmp_path)
    assert embedder.calls == 1  # second call came from the cache

    load_or_build_embeddings([ROW_A], embedder, tmp_path)
    assert embedder.calls == 2  # chunks changed, so it re-embedded