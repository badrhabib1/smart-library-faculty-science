# Architecture

```
Browser (HTML / CSS / vanilla JS)
   |  pages (Jinja)           fetch() JSON + CSRF header
   v                          v
Flask routes  ---------------------------------------------
  main.py (pages)   auth.py (login)   admin.py (CRUD)   api.py (chat, pdf, status)
   |
   v
services/
  search.py ----> embeddings.py (SentenceTransformer | test hash encoder)
      |           vector_index.py (FAISS, NumPy fallback)
  chat.py  -----> search.py + llm.py (Gemini REST)
  pdf.py   -----> embeddings.py + vector_index.py + llm.py
   |
   v
models.py (all SQL, parameterized)  -->  SQLite: books, admins, pdf_documents, pdf_chunks
```

## Request flows

**Smart search** `/books?q=...`
1. Query is embedded with the same multilingual model as the books.
2. FAISS (`IndexFlatIP` over L2-normalised vectors = cosine similarity) returns nearest books.
3. Books under `SEARCH_MIN_SCORE` are dropped; keyword-only matches (e.g. an author surname) are appended.
4. If the model is not ready, keyword search (IDF-weighted) is used and the page says so.
The index is rebuilt automatically when any book text changes (SHA-1 signature of the catalog).

**Chatbot** `POST /api/chat`
1. RETRIEVE: top books for the question (semantic, else keyword).
2. AUGMENT: only those books go into the prompt as `LIBRARY CATALOG` with `[B<id>]` tags.
3. GENERATE: Gemini answers under rules (no invented books, label general knowledge).
4. Book cards are built from the database for tags that match retrieved ids; unknown tags are dropped.
Without a key, or on any API error, a fallback lists the retrieved catalog books with a clear notice.

**PDF assistant** `POST /api/pdf/upload`, `POST /api/pdf/ask`
Upload: extension + `%PDF-` signature + size + page checks, in-memory extraction with pypdf (the file is never
saved), page-aware chunks (900 chars, 150 overlap), embeddings, stored in SQLite (auto-deleted after
`PDF_TTL_HOURS`). Ask: retrieve top chunks, send only those inside `<excerpt page="n">` tags, show them with
page numbers, and map the model's `NOT_FOUND_IN_DOCUMENT` marker to a "not in this document" message.
Documents belong to the browser session that uploaded them.

## Security design
* Passwords: Werkzeug salted hashes; login rate limit; same work for unknown users; new session on login.
* CSRF token on every POST/DELETE (forms and fetch). Strict CSP (no inline script/style), nosniff, frame deny.
* Jinja auto-escaping; chat/PDF text inserted via `textContent` in the browser.
* SQL only through `?` placeholders. Category/availability filters validated against allowed values.
* Open-redirect protection for `next` parameters. Upload size enforced by Flask and again in code.
* Secrets only from environment variables; the API key travels in a request header and is never logged.
* PDF text is treated as untrusted: delimiters neutralised, injection phrases flagged to the user, system prompt forbids following it.

## Why these choices (for the judges)
* **Sentence-Transformers multilingual MiniLM**: free, local, handles Arabic and English, no API needed.
* **FAISS**: standard, fast nearest-neighbour search; NumPy fallback keeps the app running if FAISS is missing.
* **RAG**: the model only phrases answers about data we retrieved, which is how we prevent invented books.
* **SQLite + Flask**: zero setup for a demo, easy to read and explain.
