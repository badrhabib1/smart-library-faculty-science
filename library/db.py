"""Database connection helpers (SQLite)."""
import sqlite3
from pathlib import Path

from flask import current_app, g

from .seed_data import SAMPLE_BOOKS


def get_db():
    """Return one connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row  # lets us use row["title"]
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def ensure_schema():
    """Create any missing tables. Safe to run many times (never deletes data)."""
    db = get_db()
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    db.executescript(schema)
    db.commit()


def init_db():
    """Create tables and load sample books if the books table is empty."""
    ensure_schema()
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    if count == 0:
        db.executemany(
            """INSERT INTO books
               (title, author, description, category, subject,
                publication_year, available, library_section,
                shelf_number, keywords)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            SAMPLE_BOOKS,
        )
        db.commit()
        return len(SAMPLE_BOOKS)
    return 0
