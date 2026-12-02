"""Application settings. Secrets come from environment variables, never from code."""
import logging
import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Reads the .env file (if it exists) into environment variables.
load_dotenv(BASE_DIR / ".env")


def _int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def _float(name, default):
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def _bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


_PLACEHOLDER_KEYS = {"", "change-this-to-a-long-random-string", "dev-only-secret"}


def _secret_key():
    key = os.environ.get("SECRET_KEY", "").strip()
    if key in _PLACEHOLDER_KEYS:
        logging.warning(
            "SECRET_KEY is not set in .env: using a temporary random key. "
            "Admin sessions will be reset every time the server restarts."
        )
        return secrets.token_hex(32)
    return key


class Config:
    # --- Core ---
    SECRET_KEY = _secret_key()
    DATABASE = str(BASE_DIR / "instance" / "library.db")

    # --- Sessions / cookies ---
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)  # True when served over HTTPS
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)

    # --- Uploads ---
    MAX_UPLOAD_MB = _int("MAX_UPLOAD_MB", 10)
    MAX_CONTENT_LENGTH = _int("MAX_UPLOAD_MB", 10) * 1024 * 1024
    PDF_MAX_PAGES = _int("PDF_MAX_PAGES", 300)
    PDF_MAX_CHUNKS = _int("PDF_MAX_CHUNKS", 1500)
    PDF_TTL_HOURS = _int("PDF_TTL_HOURS", 24)  # uploaded-document text is deleted after this

    # --- Embeddings / semantic search ---
    # "sentence-transformers" (real model) or "hash" (offline lexical test backend)
    EMBEDDING_BACKEND = os.environ.get("EMBEDDING_BACKEND", "sentence-transformers")
    EMBEDDING_MODEL = os.environ.get(
        "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )
    EMBEDDING_PRELOAD = _bool("EMBEDDING_PRELOAD", True)
    SEARCH_MIN_SCORE = _float("SEARCH_MIN_SCORE", 0.30)  # cosine similarity threshold (books)
    PDF_MIN_SCORE = _float("PDF_MIN_SCORE", 0.20)        # cosine similarity threshold (PDF chunks)

    # --- Gemini (optional) ---
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash").strip()
    GEMINI_TIMEOUT = _int("GEMINI_TIMEOUT", 25)

    # --- Chat limits ---
    MAX_CHAT_CHARS = 1000
    CHAT_RATE_LIMIT = _int("CHAT_RATE_LIMIT", 20)  # requests per minute per IP

    # --- Admin bootstrap (used by init_db.py / create_admin.py) ---
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "").strip()
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
