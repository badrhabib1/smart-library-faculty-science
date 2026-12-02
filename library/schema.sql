CREATE TABLE IF NOT EXISTS books (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    title            TEXT    NOT NULL,
    author           TEXT    NOT NULL,
    description      TEXT    NOT NULL,
    category         TEXT    NOT NULL,
    subject          TEXT    NOT NULL,
    publication_year INTEGER,
    available        INTEGER NOT NULL DEFAULT 1,  -- 1 = available, 0 = borrowed
    library_section  TEXT    NOT NULL,
    shelf_number     TEXT    NOT NULL,
    keywords         TEXT    NOT NULL DEFAULT ''  -- comma-separated
);

-- Administrators (passwords are stored only as salted hashes)
CREATE TABLE IF NOT EXISTS admins (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Uploaded PDFs: only extracted text chunks are stored (never the PDF file itself)
CREATE TABLE IF NOT EXISTS pdf_documents (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    filename      TEXT    NOT NULL,
    pages         INTEGER NOT NULL,
    chunk_count   INTEGER NOT NULL,
    embed_backend TEXT    NOT NULL DEFAULT 'none',  -- which embedder produced the vectors
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pdf_chunks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id      INTEGER NOT NULL REFERENCES pdf_documents(id) ON DELETE CASCADE,
    page        INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    text        TEXT    NOT NULL,
    embedding   BLOB
);
CREATE INDEX IF NOT EXISTS idx_pdf_chunks_doc ON pdf_chunks(doc_id);
