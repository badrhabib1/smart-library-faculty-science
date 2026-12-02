# Testing report

Environment used for testing: Linux sandbox, Python 3.12, Flask 3.1, faiss-cpu 1.16, pypdf 7.1, pytest 9.
**Not Windows, not a real browser, no internet access to Hugging Face or Google.** The limits below matter.

## Automated tests: 88 passed, 0 failed (`python -m pytest tests`)

| File | Tests | Covers |
|---|---|---|
| test_baseline.py | 6 | Phase 1 features still work (6 home cards, 31 books, search, shelf info, detail page, 404) |
| test_i18n.py | 4 | English/Arabic switch, RTL, open-redirect protection, unknown language |
| test_admin.py | 11 | Login required, wrong password, lockout, hashed passwords, add/edit/delete, validation, CSRF, logout |
| test_security.py | 9 | Headers + CSP, no inline scripts, CSRF on API, SQL injection (search, login), XSS escaping, cookie flags, key never leaked |
| test_search.py | 13 | FAISS index, semantic ranking, scores, filters, keyword mode, author merge, fallback, index refresh on add/delete, Arabic query |
| test_llm_chat.py | 21 | Gemini request format (key in header), 401/403/404/429/5xx/timeout/network/blocked mapping, chatbot fallback, no invented books, fake book ids dropped, history sanitising, rate limit |
| test_pdf.py | 24 | Valid upload, wrong type, fake PDF, empty, oversize (413), scanned PDF, page limit, corrupt, CSRF, page-numbered excerpts, "not found", Gemini + NOT_FOUND mapping, failure fallback, summarize, session privacy, delete, expiry, nothing saved to disk, keyword mode, prompt-injection detection/sanitising/prompt structure, off-topic regression |

## Manual checks on a live server (default config, model package not installed)
* Pages `/ /books /books/1 /assistant /pdf /admin/login` return 200; unknown URL returns 404; `/admin/` redirects when logged out.
* Real HTTP login + dashboard works; POST without CSRF returns 400.
* With the real embedding backend unavailable, search and chat degrade to keyword fallback with a visible notice and **no crash**.
* All pages render in Arabic with `dir="rtl"`; English/Arabic translation keys match exactly.
* Clean-room test: unzipping the project into an empty folder, new venv, `init_db.py` + all tests pass.
* `docs/sample.pdf` uploaded and queried through the real code path.

## Bugs found and fixed during testing
1. Oversized upload returned 400 instead of 413 (a broad `except` swallowed the size error). Fixed.
2. Keyword fallback returned weakly related books for chat; added IDF weighting and a relative cutoff.
3. The test encoder counted stop-words, so an off-topic PDF question matched; fixed and a regression test added.

## NOT verified (be honest with the judges)
| Item | Why | What to do |
|---|---|---|
| **Real Sentence-Transformers model** (Arabic + English quality, `SEARCH_MIN_SCORE` / `PDF_MIN_SCORE` values) | Sandbox cannot reach huggingface.co and has no space for PyTorch. Tests use an offline lexical encoder that does **not** understand meaning | On your PC run `python download_model.py`, then `python search_debug.py "كتاب عن أنظمة التشغيل"` and tune the thresholds |
| **Real Gemini API** | No API key available. Request format follows Google's documented REST API and is tested against a mock only | Add a key and try the chat/PDF pages; read the error message if it fails |
| **Browser behaviour** (JavaScript UI, layout on phone/tablet, RTL appearance) | No browser in the sandbox. JS files passed a syntax check (`node --check`) and the pages/API they call are tested, but the UI interaction itself was not run | Open the pages on desktop and phone and report any visual problems |
| **Windows execution** | Tested on Linux | Follow README; report any error text |
| Behaviour of a real LLM against prompt injection | Only the prompt construction and sanitising are tested, not the model's reaction | Try a PDF containing injected text once Gemini is configured |
