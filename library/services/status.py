"""Reports which AI components are active (never exposes secrets)."""
from .embeddings import get_embedder
from .vector_index import faiss_available


def ai_status(config):
    embedder = get_embedder(config)
    return {
        "gemini": bool(config["GEMINI_API_KEY"]),
        "gemini_model": config["GEMINI_MODEL"] if config["GEMINI_API_KEY"] else None,
        "embedding_backend": embedder.backend,
        "embeddings": embedder.state(),  # ready | loading | not_loaded | unavailable
        "faiss": faiss_available(),
    }
