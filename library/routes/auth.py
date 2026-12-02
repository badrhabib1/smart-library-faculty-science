"""Administrator login / logout."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .. import i18n, models
from ..security import client_ip, limiter, safe_next
from ..validation import clean_text

bp = Blueprint("auth", __name__, url_prefix="/admin")

# Used to spend the same time when the username does not exist (prevents user enumeration).
_DUMMY_HASH = generate_password_hash("not-a-real-password")
MAX_FAILURES = 5
WINDOW_SECONDS = 300


@bp.route("/login", methods=["GET", "POST"])
def login():
    status = 200
    if request.method == "POST":
        key = f"login:{client_ip()}"
        if limiter().count(key, WINDOW_SECONDS) >= MAX_FAILURES:
            flash(i18n.translate("login_locked"), "error")
            status = 429
        else:
            username = clean_text(request.form.get("username"))[:100]
            password = request.form.get("password", "")[:200]
            admin = models.get_admin_by_username(username)
            ok = check_password_hash(admin["password_hash"] if admin else _DUMMY_HASH, password)
            if admin and ok:
                limiter().reset(key)
                lang = session.get("lang")
                session.clear()                       # new session after login
                if lang:
                    session["lang"] = lang
                session["admin_id"] = admin["id"]
                session.permanent = True
                return redirect(safe_next(request.args.get("next"), url_for("admin.dashboard")))
            limiter().add(key)
            flash(i18n.translate("login_failed"), "error")
            status = 401
    return render_template("login.html", no_admin=models.count_admins() == 0), status


@bp.route("/logout", methods=["POST"])
def logout():
    session.pop("admin_id", None)
    flash(i18n.translate("logged_out"), "ok")
    return redirect(url_for("main.index"))
