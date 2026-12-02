"""Vector index: finds the stored vectors most similar to a query vector.

Vectors are L2-normalised, so the inner product equals cosine similarity
(1.0 = same direction/meaning, 0 = unrelated). FAISS does the nearest-neighbour
search. If FAISS cannot be imported we fall back to plain NumPy (same results).
"""
import numpy as np

try:
    import faiss  # faiss-cpu
except Exception:  # pragma: no cover - depends on the machine
    faiss = None


def faiss_available():
    return faiss is not None


class VectorIndex:
    def __init__(self, vectors):
        self.vectors = np.ascontiguousarray(vectors, dtype="float32")
        self.size, self.dim = self.vectors.shape
        self.uses_faiss = faiss is not None
        if self.uses_faiss:
            self._index = faiss.IndexFlatIP(self.dim)
            self._index.add(self.vectors)

    def search(self, query_vector, k):
        """Return [(row_number, cosine_score), ...] best first."""
        if self.size == 0:
            return []
        k = min(k, self.size)
        q = np.ascontiguousarray(np.asarray(query_vector, dtype="float32").reshape(1, -1))
        if self.uses_faiss:
            scores, ids = self._index.search(q, k)
            return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i >= 0]
        scores = (self.vectors @ q[0])
        order = np.argsort(-scores)[:k]
        return [(int(i), float(scores[i])) for i in order]
