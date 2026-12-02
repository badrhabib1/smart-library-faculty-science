"""Text embeddings.

An embedding turns text into a list of numbers so that texts with similar MEANING
get similar numbers. Two backends exist:

  * "sentence-transformers": a real multilingual neural model (Arabic + English).
    It is loaded in a background thread so the website starts immediately.
  * "hash": a tiny offline word-hashing encoder. It does NOT understand meaning;
    it exists only so the rest of the pipeline can be tested without a download.
"""
import logging
import re
import threading
import time
import zlib

import numpy as np

from .text_utils import STOPWORDS

log = logging.getLogger(__name__)
HASH_DIM = 512
RETRY_AFTER_SECONDS = 300
_WORD = re.compile(r"\w+", re.UNICODE)


class Embedder:
    def __init__(self, backend, model_name):
        self.backend = backend
        self.model_name = model_name
        self._model = None
        self._loading = False
        self._error = None
        self._failed_at = 0.0
        self._lock = threading.Lock()

    @property
    def signature(self):
        """Identifies the vector space; vectors from different signatures are not comparable."""
        return "hash" if self.backend == "hash" else f"st:{self.model_name}"

    # ---- state ---------------------------------------------------------
    def state(self):
        if self.backend == "hash":
            return "ready"
        if self._model is not None:
            return "ready"
        if self._loading:
            return "loading"
        if self._error:
            return "unavailable"
        return "not_loaded"

    def available(self):
        """Non-blocking: True only when vectors can be produced right now."""
        if self.backend == "hash" or self._model is not None:
            return True
        if not self._loading and (not self._failed_at or time.time() - self._failed_at > RETRY_AFTER_SECONDS):
            self.start_background_load()
        return False

    # ---- loading -------------------------------------------------------
    def start_background_load(self):
        with self._lock:
            if self._loading or self._model is not None or self.backend == "hash":
                return
            self._loading = True
        threading.Thread(target=self._load, daemon=True, name="embedding-loader").start()

    def load_blocking(self):
        """Used by download_model.py to pre-download the model."""
        self._loading = True
        self._load()
        return self._model is not None

    def _load(self):
        try:
            from sentence_transformers import SentenceTransformer  # imported lazily (slow)
            log.info("Loading embedding model %s ...", self.model_name)
            self._model = SentenceTransformer(self.model_name)
            self._error = None
            log.info("Embedding model ready.")
        except Exception as exc:  # network error, missing package, ...
            self._error = f"{type(exc).__name__}: {exc}"[:300]
            self._failed_at = time.time()
            log.warning("Embedding model could not be loaded: %s", self._error)
        finally:
            self._loading = False

    @property
    def error(self):
        return self._error

    # ---- encoding ------------------------------------------------------
    def encode(self, texts):
        """Return an (n, dim) float32 array of L2-normalised vectors."""
        texts = list(texts)
        if self.backend == "hash":
            return _hash_encode(texts)
        if self._model is None:
            raise RuntimeError("Embedding model is not loaded")
        vecs = self._model.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True,
            show_progress_bar=False, batch_size=32,
        )
        return np.asarray(vecs, dtype="float32")


def _hash_encode(texts):
    out = np.zeros((len(texts), HASH_DIM), dtype="float32")
    for row, text in enumerate(texts):
        for word in _WORD.findall(text.lower()):
            if word in STOPWORDS:  # common words carry no meaning; skip them
                continue
            if len(word) > 3 and word.endswith("s"):
                word = word[:-1]
            h = zlib.crc32(word.encode("utf-8"))
            out[row, h % HASH_DIM] += 1.0
        norm = np.linalg.norm(out[row])
        if norm > 0:
            out[row] /= norm
    return out


_embedders = {}
_embedders_lock = threading.Lock()


def get_embedder(config):
    key = (config["EMBEDDING_BACKEND"], config["EMBEDDING_MODEL"])
    with _embedders_lock:
        if key not in _embedders:
            _embedders[key] = Embedder(*key)
        return _embedders[key]
