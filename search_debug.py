"""Show semantic scores for a query (to tune SEARCH_MIN_SCORE):  python search_debug.py "your query" """
import sys

from library import create_app
from library.services import search

query = " ".join(sys.argv[1:]) or "beginner book about operating systems"
app = create_app()
with app.app_context():
    from library.services.embeddings import get_embedder
    emb = get_embedder(app.config)
    if app.config["EMBEDDING_BACKEND"] != "hash":
        print("Loading model (first run may download it)...")
        emb.load_blocking()
    hits = search.semantic_search(query, k=10)
    if hits is None:
        sys.exit(f"Semantic search unavailable: {emb.error}")
    print(f"Query: {query}   (threshold {app.config['SEARCH_MIN_SCORE']})")
    for book, score in hits:
        print(f"  {score:.3f}  {book['title']}")
