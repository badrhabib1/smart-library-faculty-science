"""All database operations. Every query is parameterized (no string-built SQL values)."""
from .db import get_db

BOOK_FIELDS = (
    "title", "author", "description", "category", "subject",
    "publication_year", "available", "library_section",
    "shelf_number", "keywords",
)


# ----------------------------------------------------------------- books
def get_all_books():
    return get_db().execute("SELECT * FROM books ORDER BY title").fetchall()


def get_book(book_id):
    return get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()


def get_books_by_ids(ids):
    ids = [int(i) for i in ids]
    if not ids:
        return []
    marks = ",".join("?" for _ in ids)
    return get_db().execute(f"SELECT * FROM books WHERE id IN ({marks})", ids).fetchall()


def list_books(category=None, available=None):
    """Books filtered by category and/or availability ('1' or '0')."""
    clauses, params = [], []
    if category:
        clauses.append("category = ?")
        params.append(category)
    if str(available) in ("0", "1"):
        clauses.append("available = ?")
        params.append(int(available))
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return get_db().execute(
        f"SELECT * FROM books {where} ORDER BY title", params
    ).fetchall()


def get_categories():
    rows = get_db().execute("SELECT DISTINCT category FROM books ORDER BY category").fetchall()
    return [r["category"] for r in rows]


def get_recommended(limit=6):
    """Simple 'recommended' list: available books, newest editions first."""
    return get_db().execute(
        "SELECT * FROM books WHERE available = 1 "
        "ORDER BY publication_year DESC, title LIMIT ?", (limit,)
    ).fetchall()


def get_stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    avail = db.execute("SELECT COUNT(*) FROM books WHERE available = 1").fetchone()[0]
    by_cat = db.execute(
        "SELECT category, COUNT(*) AS n FROM books GROUP BY category ORDER BY category"
    ).fetchall()
    return {"total": total, "available": avail, "borrowed": total - avail, "by_category": by_cat}


def search_books_keyword(query):
    """Phase 1 substring search (kept for backward compatibility)."""
    like = f"%{query.strip()}%"
    return get_db().execute(
        """SELECT * FROM books
           WHERE title LIKE ? OR author LIKE ? OR subject LIKE ?
              OR keywords LIKE ? OR description LIKE ?
           ORDER BY title""",
        (like, like, like, like, like),
    ).fetchall()


def add_book(data):
    db = get_db()
    placeholders = ", ".join("?" for _ in BOOK_FIELDS)
    cur = db.execute(
        f"INSERT INTO books ({', '.join(BOOK_FIELDS)}) VALUES ({placeholders})",
        tuple(data[f] for f in BOOK_FIELDS),
    )
    db.commit()
    return cur.lastrowid


def update_book(book_id, data):
    db = get_db()
    assignments = ", ".join(f"{f} = ?" for f in BOOK_FIELDS)
    db.execute(
        f"UPDATE books SET {assignments} WHERE id = ?",
        tuple(data[f] for f in BOOK_FIELDS) + (book_id,),
    )
    db.commit()


def delete_book(book_id):
    db = get_db()
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()


# ----------------------------------------------------------------- admins
def get_admin(admin_id):
    return get_db().execute("SELECT * FROM admins WHERE id = ?", (admin_id,)).fetchone()


def get_admin_by_username(username):
    return get_db().execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()


def count_admins():
    return get_db().execute("SELECT COUNT(*) FROM admins").fetchone()[0]


def create_admin(username, password_hash):
    db = get_db()
    cur = db.execute(
        "INSERT INTO admins (username, password_hash) VALUES (?, ?)", (username, password_hash)
    )
    db.commit()
    return cur.lastrowid


def set_admin_password(username, password_hash):
    db = get_db()
    db.execute("UPDATE admins SET password_hash = ? WHERE username = ?", (password_hash, username))
    db.commit()


# ----------------------------------------------------------------- PDF documents
def create_pdf_document(filename, pages, chunks, embed_backend):
    """chunks: list of dicts {page, index, text, embedding(bytes|None)}"""
    db = get_db()
    cur = db.execute(
        "INSERT INTO pdf_documents (filename, pages, chunk_count, embed_backend) VALUES (?, ?, ?, ?)",
        (filename, pages, len(chunks), embed_backend),
    )
    doc_id = cur.lastrowid
    db.executemany(
        "INSERT INTO pdf_chunks (doc_id, page, chunk_index, text, embedding) VALUES (?, ?, ?, ?, ?)",
        [(doc_id, c["page"], c["index"], c["text"], c.get("embedding")) for c in chunks],
    )
    db.commit()
    return doc_id


def get_pdf_document(doc_id):
    return get_db().execute("SELECT * FROM pdf_documents WHERE id = ?", (doc_id,)).fetchone()


def get_pdf_chunks(doc_id):
    return get_db().execute(
        "SELECT * FROM pdf_chunks WHERE doc_id = ? ORDER BY chunk_index", (doc_id,)
    ).fetchall()


def delete_pdf_document(doc_id):
    db = get_db()
    db.execute("DELETE FROM pdf_documents WHERE id = ?", (doc_id,))
    db.commit()


def delete_old_pdf_documents(hours):
    db = get_db()
    db.execute("DELETE FROM pdf_documents WHERE created_at < datetime('now', ?)", (f"-{int(hours)} hours",))
    db.commit()
