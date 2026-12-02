"""Book search: semantic (embeddings + FAISS) with a keyword fallback.

Flow for one query:
  1. Embed the query with the same model used for the books.
  2. FAISS returns the most similar books (cosine score).
  3. Books below the score threshold are dropped.
  4. Keyword matches that semantic search missed (e.g. an author's surname) are appended.
  5. If the embedding model is not ready, the keyword result is used alone.
"""
import hashlib
import math
import threading

from flask import current_app

from .. import models
from .embeddings import get_embedder
from .text_utils import content_tokens, stem, tokenize, words_match
from .vector_index import VectorIndex

_lock = threading.RLock()
_cache = {"signature": None, "index": None, "ids": []}


def book_text(book):
    """The text that represents a book in vector space."""
    return (
        f"{book['title']}. {book['author']}. {book['category']}. {book['subject']}. "
        f"{book['description']} Keywords: {book['keywords']}"
    )


def _catalog_signature(books, embedder):
    h = hashlib.sha1(embedder.signature.encode())
    for b in books:
        h.update(f"{b['id']}|{book_text(b)}".encode("utf-8"))
    return h.hexdigest()


def _get_index(embedder):
    """Build (or reuse) the FAISS index. Rebuilds automatically if any book changed."""
    books = models.get_all_books()
    signature = _catalog_signature(books, embedder)
    with _lock:
        if _cache["signature"] == signature and _cache["index"] is not None:
            return _cache["index"], _cache["ids"]
        if not books:
            return None, []
        vectors = embedder.encode([book_text(b) for b in books])
        _cache.update(signature=signature, index=VectorIndex(vectors), ids=[b["id"] for b in books])
        return _cache["index"], _cache["ids"]


def reset_cache():
    with _lock:
        _cache.update(signature=None, index=None, ids=[])


# ---------------------------------------------------------------- semantic
def semantic_search(query, k=10):
    """[(book_row, score)] or None when the embedding model is not available."""
    embedder = get_embedder(current_app.config)
    if not embedder.available():
        return None
    try:
        index, ids = _get_index(embedder)
        if index is None:
            return []
        qvec = embedder.encode([query])[0]
        hits = index.search(qvec, k)
    except Exception as exc:
        current_app.logger.warning("Semantic search failed, using keyword fallback: %s", exc)
        return None
    min_score = current_app.config["SEARCH_MIN_SCORE"]
    by_id = {b["id"]: b for b in models.get_all_books()}
    return [(by_id[ids[i]], s) for i, s in hits if s >= min_score and ids[i] in by_id]


# ---------------------------------------------------------------- keyword
def keyword_search(query, books):
    """[(book_row, points)] ranked by how many query words appear in which fields.

    Rare words count more than common ones (IDF): "cybersecurity" matters more than "beginner".
    """
    tokens = content_tokens(query)
    phrase = " ".join(tokenize(query))
    if not tokens and not phrase:
        return []
    indexed = []
    for b in books:
        indexed.append((b, {
            "title": [stem(w) for w in tokenize(b["title"])],
            "author": [stem(w) for w in tokenize(b["author"])],
            "subject": [stem(w) for w in tokenize(b["subject"])],
            "keywords": [stem(w) for w in tokenize(b["keywords"])],
            "description": [stem(w) for w in tokenize(b["description"])],
        }))
    weights = {"title": 3, "author": 3, "subject": 2, "keywords": 2, "description": 1}

    idf = {}
    for tok in tokens:
        df = sum(1 for _, f in indexed if any(words_match(tok, f[name]) for name in weights))
        idf[tok] = math.log(1 + len(indexed) / max(df, 1))

    ranked = []
    for b, fields in indexed:
        points = 0.0
        for tok in tokens:
            for name, weight in weights.items():
                if words_match(tok, fields[name]):
                    points += weight * idf[tok]
        if phrase and phrase in " ".join(tokenize(b["title"])):
            points += 5
        if points > 0:
            ranked.append((b, points))
    ranked.sort(key=lambda x: (-x[1], x[0]["title"]))
    return ranked


# ---------------------------------------------------------------- public API
def search(query, category=None, available=None, mode="smart", limit=30):
    """Return {"results": [{"book", "score"}], "method": str, "semantic_unavailable": bool}.

    score is a cosine similarity (0..1) for semantic hits and None otherwise.
    """
    query = (query or "").strip()
    pool = models.list_books(category=category, available=available)
    if not query:
        return {"results": [{"book": b, "score": None} for b in pool], "method": "all",
                "semantic_unavailable": False}

    allowed = {b["id"] for b in pool}
    keyword_hits = keyword_search(query, pool)

    if mode == "keyword":
        return {"results": [{"book": b, "score": None, "points": p} for b, p in keyword_hits[:limit]],
                "method": "keyword", "semantic_unavailable": False}

    semantic = semantic_search(query, k=max(limit, 50))
    if semantic is None:  # model not ready -> fallback
        return {"results": [{"book": b, "score": None, "points": p} for b, p in keyword_hits[:limit]],
                "method": "keyword", "semantic_unavailable": True}

    results = [{"book": b, "score": s} for b, s in semantic if b["id"] in allowed]
    seen = {r["book"]["id"] for r in results}
    for b, p in keyword_hits:
        if b["id"] not in seen:
            results.append({"book": b, "score": None, "points": p})
    return {"results": results[:limit], "method": "semantic", "semantic_unavailable": False}


def retrieve_for_chat(query, k=5):
    """Top books for the chatbot (same retrieval, no filters)."""
    out = search(query, limit=max(k * 3, 15))
    if out["method"] == "all":
        return []
    results = out["results"]
    # Keyword-only hits much weaker than the best keyword hit are noise: drop them.
    best = max((r["points"] for r in results if r.get("points")), default=0)
    results = [r for r in results if r.get("points") is None or r["points"] >= best * 0.5]
    return results[:k]
