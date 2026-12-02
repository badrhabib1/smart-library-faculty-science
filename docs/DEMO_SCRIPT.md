# 3-5 minute demo (suggested)

Before: run `python download_model.py`, start the app, (optional) set `GEMINI_API_KEY`. Keep `sample.pdf` ready.

1. **Home (20 s)** Show the page, switch language to Arabic (RTL), switch back.
2. **Natural-language search (60 s)** Search `beginner book about operating systems`. Point out relevance bars,
   availability and shelf location. Search in Arabic. Show "Keyword only" for contrast.
3. **Book detail (20 s)** Open a book: section + shelf locator.
4. **Assistant (60 s)** Ask "Recommend a book about computer networks". Show the book cards (from the database).
   Ask "Explain the difference between TCP and UDP" and show the *General explanation* label (needs Gemini).
   Ask for a book that does not exist (e.g. cooking) to show it does not invent one.
5. **PDF (60 s)** Upload `sample.pdf`, ask a question, show page-numbered excerpts, then ask something not in the
   document to show "not found".
6. **Admin (30 s)** Log in, add a book, search for it immediately.

Prepare answers for: How does semantic search work? Why FAISS? How do you prevent invented books? What if the API
is down? How is the admin protected? What are the limitations?
