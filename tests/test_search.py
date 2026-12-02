from library import models
from library.services import search as S
from library.services.vector_index import VectorIndex, faiss_available
import numpy as np

def titles(out):
    return [r["book"]["title"] for r in out["results"]]

def test_faiss_is_installed():
    assert faiss_available()

def test_vector_index_returns_nearest():
    v = np.eye(3, dtype="float32")
    idx = VectorIndex(v)
    assert idx.search(np.array([0, 1, 0], dtype="float32"), 1)[0][0] == 1

def test_semantic_ranks_relevant_books_first(app):
    with app.app_context():
        out = S.search("operating systems for beginners")
        assert out["method"] == "semantic"
        assert any("Operating System" in t for t in titles(out)[:3])
        assert out["results"][0]["score"] is not None

def test_scores_are_between_0_and_1(app):
    with app.app_context():
        out = S.search("computer networks")
        assert all(0 <= r["score"] <= 1.0001 for r in out["results"] if r["score"] is not None)

def test_filters_apply(app):
    with app.app_context():
        out = S.search("databases", category="Computer Science", available="1")
        assert out["results"] and all(r["book"]["category"] == "Computer Science" and r["book"]["available"] for r in out["results"])

def test_keyword_mode(app):
    with app.app_context():
        out = S.search("python", mode="keyword")
        assert out["method"] == "keyword" and titles(out) == ["Python Crash Course"]

def test_author_found_by_keyword_merge(app):
    with app.app_context():
        assert "Python Crash Course" in titles(S.search("Matthes"))

def test_fallback_when_embeddings_unavailable(app, monkeypatch):
    monkeypatch.setattr(S, "semantic_search", lambda q, k=10: None)
    with app.app_context():
        out = S.search("beginner python")
        assert out["method"] == "keyword" and out["semantic_unavailable"] is True
        assert "Python Crash Course" in titles(out)

def test_page_shows_fallback_notice(client, monkeypatch):
    monkeypatch.setattr(S, "semantic_search", lambda q, k=10: None)
    r = client.get("/books?q=python")
    assert b"keyword search was used" in r.data and r.data.count(b"<article") >= 1

def test_new_book_is_searchable_without_restart(app):
    with app.app_context():
        S.search("quantum")  # builds index
        models.add_book(dict(title="Zebra Taxonomy Handbook", author="Z", description="Stripes of zebras",
            category="Biology", subject="Zoology", publication_year=2020, available=1,
            library_section="S", shelf_number="Q-1", keywords="zebra, stripes"))
        assert "Zebra Taxonomy Handbook" in titles(S.search("zebra stripes"))

def test_deleted_book_disappears(app):
    with app.app_context():
        S.search("python")
        pid = [b["id"] for b in models.get_all_books() if b["title"] == "Python Crash Course"][0]
        models.delete_book(pid)
        assert "Python Crash Course" not in titles(S.search("python"))

def test_arabic_query_does_not_crash(app):
    with app.app_context():
        out = S.search("كتاب عن أنظمة التشغيل")
        assert out["method"] in ("semantic", "keyword")

def test_relevance_bar_rendered(client):
    assert b"<progress" in client.get("/books?q=operating+systems").data
