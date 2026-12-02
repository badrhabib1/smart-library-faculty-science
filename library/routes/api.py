"""JSON API used by the chat and PDF pages."""
from flask import Blueprint, current_app, jsonify, request, session
from werkzeug.exceptions import RequestEntityTooLarge

from .. import i18n, models
from ..security import client_ip, limiter
from ..services import chat as chat_service
from ..services import pdf as pdf_service
from ..services.status import ai_status

bp = Blueprint("api", __name__, url_prefix="/api")
MAX_DOCS_PER_SESSION = 5


def error(key, status, **fmt):
    return jsonify({"error": {"message": i18n.translate(key, **fmt)}}), status


def too_many(bucket, limit, window=60):
    return not limiter().allow(f"{bucket}:{client_ip()}", limit, window)


@bp.get("/status")
def status():
    return jsonify(ai_status(current_app.config))


# ------------------------------------------------------------------ chat
@bp.post("/chat")
def chat():
    cfg = current_app.config
    if too_many("chat", cfg["CHAT_RATE_LIMIT"]):
        return error("err_rate", 429)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("message"), str):
        return error("err_empty_message", 400)
    message = data["message"].strip()
    if not message:
        return error("err_empty_message", 400)
    if len(message) > cfg["MAX_CHAT_CHARS"]:
        return error("err_message_long", 400, n=cfg["MAX_CHAT_CHARS"])
    try:
        return jsonify(chat_service.answer(message, data.get("history"), i18n.current_lang()))
    except Exception:
        current_app.logger.exception("Chat failed")
        return error("chat_error", 500)


# ------------------------------------------------------------------ PDF
def _session_docs():
    return [i for i in session.get("pdf_docs", []) if isinstance(i, int)]


def _owned_document(raw_id):
    """A document is only accessible to the browser session that uploaded it."""
    try:
        doc_id = int(raw_id)
    except (TypeError, ValueError):
        return None
    if doc_id not in _session_docs():
        return None
    return models.get_pdf_document(doc_id)


@bp.post("/pdf/upload")
def pdf_upload():
    cfg = current_app.config
    if too_many("pdf-upload", 6):
        return error("err_rate", 429)
    try:
        filename, total_pages, pages = pdf_service.read_upload(
            request.files.get("file"), cfg["MAX_UPLOAD_MB"], cfg["PDF_MAX_PAGES"])
        chunks = pdf_service.chunk_pages(pages)
        doc_id = pdf_service.store_document(filename, total_pages, chunks)
    except RequestEntityTooLarge:
        return error("pdf_err_size", 413, mb=cfg["MAX_UPLOAD_MB"])
    except pdf_service.PdfError as exc:
        fmt = {"mb": cfg["MAX_UPLOAD_MB"], "n": cfg["PDF_MAX_PAGES"], **exc.fmt}
        return error(exc.key, 400, **fmt)
    except Exception:
        current_app.logger.exception("PDF upload failed")
        return error("pdf_err_corrupt", 400)

    docs = _session_docs() + [doc_id]
    while len(docs) > MAX_DOCS_PER_SESSION:       # keep only the newest documents
        models.delete_pdf_document(docs.pop(0))
    session["pdf_docs"] = docs

    doc = models.get_pdf_document(doc_id)
    return jsonify({
        "id": doc_id, "filename": doc["filename"], "pages": doc["pages"], "chunks": doc["chunk_count"],
        "retrieval": "semantic" if doc["embed_backend"] != "none" else "keyword",
        "warning": (i18n.translate("injection_warning") if pdf_service.scan_document_for_injection(doc_id) else None),
    })


@bp.post("/pdf/ask")
def pdf_ask():
    cfg = current_app.config
    if too_many("pdf-ask", cfg["CHAT_RATE_LIMIT"]):
        return error("err_rate", 429)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("pdf_err_question", 400)
    doc = _owned_document(data.get("doc_id"))
    if doc is None:
        return error("pdf_err_missing", 404)
    lang = i18n.current_lang()
    try:
        if data.get("mode") == "summarize":
            return jsonify(pdf_service.summarize(doc, lang))
        question = data.get("question")
        if not isinstance(question, str) or not question.strip():
            return error("pdf_err_question", 400)
        if len(question) > cfg["MAX_CHAT_CHARS"]:
            return error("err_message_long", 400, n=cfg["MAX_CHAT_CHARS"])
        return jsonify(pdf_service.ask(doc, question.strip(), lang))
    except Exception:
        current_app.logger.exception("PDF question failed")
        return error("chat_error", 500)


@bp.delete("/pdf/<int:doc_id>")
def pdf_delete(doc_id):
    if _owned_document(doc_id) is None:
        return error("pdf_err_missing", 404)
    models.delete_pdf_document(doc_id)
    session["pdf_docs"] = [i for i in _session_docs() if i != doc_id]
    return jsonify({"ok": True, "message": i18n.translate("pdf_deleted")})
