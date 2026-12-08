import hashlib
import json
from pathlib import Path

import numpy as np

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def embedding_text(row):
    """What the model reads for each chunk: a short header plus the code itself."""
    file_path, _, _, kind, name, text = row
    header = f"code in {file_path}" if kind == "window" else f"{kind} {name} in {file_path}"
    return f"{header}\n{text}"


class Embedder:
    def __init__(self, model_name=MODEL_NAME):
        from sentence_transformers import SentenceTransformer  # imported here: it is slow to load

        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def encode(self, texts, batch_size=32):
        vectors = self.model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=True,  # unit length, so dot product == cosine similarity
            show_progress_bar=len(texts) > 100,
        )
        return np.asarray(vectors, dtype="float32")


class VectorIndex:
    """Exact nearest-neighbour search: compare the query with every chunk vector."""

    def __init__(self, matrix):
        self.matrix = np.asarray(matrix, dtype="float32")

    def search(self, query_vector, k=5):
        scores = self.matrix @ query_vector
        k = min(k, len(scores))
        top = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in top]


def fingerprint(texts, model_name):
    digest = hashlib.sha256(model_name.encode("utf-8"))
    for text in texts:
        digest.update(text.encode("utf-8"))
        digest.update(b"\x00")
    return digest.hexdigest()


def load_or_build_embeddings(rows, embedder, cache_dir="."):
    """Embed every chunk once and cache it. Re-embeds only if the chunks or model changed."""
    texts = [embedding_text(r) for r in rows]
    fp = fingerprint(texts, embedder.model_name)
    npy_path = Path(cache_dir) / "embeddings.npy"
    meta_path = Path(cache_dir) / "embeddings_meta.json"

    if npy_path.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("fingerprint") == fp:
            return np.load(npy_path)

    vectors = embedder.encode(texts)
    np.save(npy_path, vectors)
    meta_path.write_text(
        json.dumps({"fingerprint": fp, "model": embedder.model_name, "count": len(texts)}),
        encoding="utf-8",
    )
    return vectors



_EMBEDDER = None


def get_embedder():
    """Load the model once per process and reuse it."""
    global _EMBEDDER
    if _EMBEDDER is None:
        _EMBEDDER = Embedder()
    return _EMBEDDER