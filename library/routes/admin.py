"""Admin dashboard: add, edit and delete books. Every route requires a logged-in admin."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import i18n, models
from ..security import current_admin
from ..validation import validate_book

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
def require_admin():
    if current_admin() is None:
        return redirect(url_for("auth.login", next=request.path))


@bp.route("/")
def dashboard():
    q = request.args.get("q", "").strip().lower()[:100]
    books = models.list_books()
    if q:
        books = [b for b in books if q in b["title"].lower() or q in b["author"].lower()]
    return render_template("admin/dashboard.html", books=books, stats=models.get_stats(), q=q)


@bp.route("/books/new", methods=["GET", "POST"])
def new_book():
    values, errors = {"available": 1}, {}
    if request.method == "POST":
        values, errors = validate_book(request.form)
        if not errors:
            models.add_book(values)
            flash(i18n.translate("saved"), "ok")
            return redirect(url_for("admin.dashboard"))
        flash(i18n.translate("form_errors"), "error")
    return render_template("admin/book_form.html", book=None, values=values, errors=errors)


@bp.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    book = models.get_book(book_id)
    if book is None:
        abort(404)
    values, errors = dict(book), {}
    if request.method == "POST":
        values, errors = validate_book(request.form)
        if not errors:
            models.update_book(book_id, values)
            flash(i18n.translate("saved"), "ok")
            return redirect(url_for("admin.dashboard"))
        flash(i18n.translate("form_errors"), "error")
    return render_template("admin/book_form.html", book=book, values=values, errors=errors)


@bp.route("/books/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    if models.get_book(book_id) is None:
        abort(404)
    models.delete_book(book_id)
    flash(i18n.translate("deleted"), "ok")
    return redirect(url_for("admin.dashboard"))
