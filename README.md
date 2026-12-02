# Smart Library AI Assistant

A bilingual (English / Arabic, with RTL) web application that helps university students
find books, locate them on the shelves, chat with an AI assistant grounded in the library
catalog, and ask questions about uploaded PDF documents.

> **Demonstration data:** the 31 books are real textbook titles, but their descriptions,
> availability, sections and shelf numbers are sample values, not the official catalog.

## Features

| Area | What it does |
|---|---|
| Catalog | Home page, book list, book detail page with a clear shelf locator, filters (category, availability), Arabic/English UI with RTL |
| Smart search | Semantic search with a multilingual Sentence-Transformers model + FAISS, relevance scores shown on cards, **keyword search as automatic fallback** |
| Admin | Login (hashed passwords), dashboard with statistics, add / edit / delete books |
| Chatbot | RAG over the book database. Book cards come from the database, never from the model's text. Works without an API key (fallback lists catalog matches) |
| PDF assistant | Upload PDF, text extraction, chunking, embeddings, vector search, answers with page-numbered excerpts, "not found in document" handling, summarization |
| Security | CSRF tokens, strict Content-Security-Policy, rate limiting, upload validation, parameterized SQL, prompt-injection guards, no secrets in code |

Features that **need an API key** (optional): chatbot answers and general explanations,
PDF answers and summaries (Gemini). Everything else, including book search, the catalog
cards in the chat, and PDF excerpt retrieval, works without a key.

## Requirements

* Windows 10/11 (no WSL needed), **Python 3.10 – 3.12** recommended
* Internet for the first install (the AI model is downloaded once, about 470 MB, plus
  PyTorch, several hundred MB)

## Install and run (Windows, Command Prompt)

```bat
:: 1. Go to the project folder
cd smart_library

:: 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate

:: 3. Install dependencies (takes a few minutes: it includes PyTorch)
pip install -r requirements.txt

:: 4. Create your settings file
copy .env.example .env
```

Open `.env` in Notepad and set at least:

```
SECRET_KEY=<paste a long random value>
```

Generate one with: `python -c "import secrets; print(secrets.token_hex(32))"`

```bat
:: 5. Create the database (safe to run again; existing data is kept)
python init_db.py

:: 6. Create the administrator account
python create_admin.py

:: 7. (Recommended before a demo) download the AI model once
python download_model.py

:: 8. Start the website
python app.py
```

Open **http://127.0.0.1:5000** in your browser. Stop the server with `Ctrl + C`.

If you already ran an earlier version, just replace the files and run steps 3, 5, 6, 8.
Your books are not touched.

### PowerShell note
If activation is blocked ("running scripts is disabled"), run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or use Command Prompt.

## Optional: enable Gemini

1. Open https://aistudio.google.com/apikey and create an API key (sign in with a Google account).
2. In `.env` set `GEMINI_API_KEY=your-key`.
3. Set `GEMINI_MODEL` to a model your key can use. **Model names and free-tier limits change
   over time**; check the model list in Google AI Studio and the official rate-limit page
   (https://ai.google.dev/gemini-api/docs/rate-limits) for current numbers.
4. Restart the app. The chat page badge should say "Gemini is connected".

The key stays on the server. It is never sent to the browser, never put in a URL, and never logged.
If the key is wrong, the model is missing, or the quota is used up, the app shows a clear
message and falls back to catalog matches / excerpts instead of crashing.

## Using the app

* **Search:** type a natural-language query, e.g. `beginner book about operating systems`.
  Switch to "Keyword only" to compare. Cards show category, availability, section, shelf, and relevance.
* **Assistant:** `/assistant`. Ask for books, or general questions. General explanations are labeled
  *"General explanation (not from the library catalog)"*.
* **PDF assistant:** `/pdf`. Upload a text-based PDF (max 10 MB by default). Ask a question and read the
  excerpts with page numbers. Scanned PDFs (images) are not supported (no OCR).
* **Admin:** `/admin` after logging in from the footer link.

## Tests

```bat
pip install -r requirements-dev.txt
python -m pytest tests -v
```

The automated tests use a small offline test encoder (`EMBEDDING_BACKEND=hash`) and a mocked Gemini
HTTP layer, so they run without internet or an API key. See `docs/TESTING_REPORT.md` for what is and
is not verified.

## Project structure

See `docs/ARCHITECTURE.md`. In short: `library/routes` (pages and API), `library/services`
(search, embeddings, FAISS, Gemini, chat, PDF), `library/models.py` (all SQL), `library/templates`,
`library/static`, `tests`.

## Configuration reference (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `SECRET_KEY` | random per start | Signs sessions. Set it, or admins are logged out on every restart |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | empty | Optional: `init_db.py` creates this admin (password min 8 chars) |
| `GEMINI_API_KEY` | empty | Enables AI answers |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Check AI Studio for models available to you |
| `EMBEDDING_BACKEND` | `sentence-transformers` | `hash` = offline test encoder (no real semantic understanding) |
| `SEARCH_MIN_SCORE` | `0.30` | Minimum cosine score for a book to count as a semantic match. Tune it with `python search_debug.py "query"` |
| `PDF_MIN_SCORE` | `0.20` | Same, for PDF excerpts |
| `MAX_UPLOAD_MB` / `PDF_MAX_PAGES` | `10` / `300` | Upload limits |
| `SESSION_COOKIE_SECURE` | `false` | Set `true` when served over HTTPS |

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip install` fails on `faiss-cpu` or `torch` | Use Python 3.12 (or 3.11) in a fresh venv. Very new Python versions may lack wheels |
| Search says "Smart search is not ready yet" | The model is still loading/downloading in the background, or could not download. Run `python download_model.py` and read the message |
| `download_model.py` fails | Check the internet connection / firewall / proxy. The app still works with keyword search |
| Chat badge says "not configured" | No `GEMINI_API_KEY` in `.env` (expected without a key) |
| "AI service rejected the API key" | Wrong key. Re-create it in AI Studio and update `.env` |
| "configured AI model was not found" | Change `GEMINI_MODEL` to a model listed in AI Studio |
| "quota is used up" | Free limits reached; wait, or check your plan |
| Admin gets logged out after restart | `SECRET_KEY` is not set in `.env` |
| "Security check failed" on a form | Reload the page (the session expired) and retry |
| `Address already in use` | Another program uses port 5000; close it or change the port in `app.py` |
| PDF: "No text could be extracted" | The PDF is scanned images; OCR is not supported |

## Known limitations

* Book records in the database are English; only the interface is translated. Arabic *queries* work
  with the multilingual model, but Arabic quality has not been measured here (see testing report).
* No OCR for scanned PDFs; very large PDFs are rejected (page and chunk limits).
* Availability is a manual flag, not a live loan-system status. Real catalog integration needs data from the library
  (CSV/Excel export recommended).
* Rate limiting and the semantic index are in-memory (single process). For many users, use a production
  WSGI server and a shared store.
* The Flask development server is used. It is fine for a demo, not for production.
* Semantic thresholds (`SEARCH_MIN_SCORE`, `PDF_MIN_SCORE`) are starting values and should be tuned.
* Prompt-injection defenses reduce the risk but cannot guarantee that a model will never follow hostile text.
