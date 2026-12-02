"""Public pages. Routes stay thin: they call models/services and render templates."""
from flask import (Blueprint, abort, current_app, redirect, render_template, request,
                   session, url_for)

from .. import i18n, models
from ..security import safe_next
from ..services import search as search_service
from ..services.status import ai_status

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    items = [{"book": b, "score": None} for b in models.get_recommended(6)]
    return render_template("index.html", items=items)


@bp.route("/books")
def books():
    query = request.args.get("q", "").strip()[:200]
    categories = models.get_categories()
    category = request.args.get("category", "").strip()
    if category not in categories:          # only accept real categories
        category = ""
    available = request.args.get("available", "")
    if available not in ("0", "1"):
        available = ""
    mode = "keyword" if request.args.get("mode") == "keyword" else "smart"

    outcome = search_service.search(query, category or None, available or None, mode)
    return render_template(
        "books.html", items=outcome["results"], method=outcome["method"],
        semantic_unavailable=outcome["semantic_unavailable"], query=query,
        categories=categories, category=category, available=available, mode=mode,
    )


@bp.route("/books/<int:book_id>")
def book_detail(book_id):
    book = models.get_book(book_id)
    if book is None:
        abort(404)
    return render_template("book_detail.html", book=book)


@bp.route("/assistant")
def assistant():
    return render_template("chat.html", status=ai_status(current_app.config))


@bp.route("/pdf")
def pdf_page():
    docs, live_ids = [], []
    for doc_id in session.get("pdf_docs", []):
        doc = models.get_pdf_document(doc_id)
        if doc is not None:
            docs.append(doc)
            live_ids.append(doc_id)
    if live_ids != session.get("pdf_docs", []):
        session["pdf_docs"] = live_ids  # forget expired documents
    return render_template("pdf.html", docs=docs, status=ai_status(current_app.config),
                           max_mb=current_app.config["MAX_UPLOAD_MB"])


@bp.route("/lang/<code>")
def set_language(code):
    if code in i18n.SUPPORTED:
        session["lang"] = code
    return redirect(safe_next(request.args.get("next"), url_for("main.index")))
