"""Security helpers: CSRF protection, admin login guard, rate limiting, safe redirects, headers."""
import hmac
import secrets
import time
from collections import defaultdict, deque
from functools import wraps
from threading import Lock

from flask import abort, current_app, redirect, request, session, url_for

from . import models


# ------------------------------------------------------------------ CSRF
def csrf_token():
    """One random token per session; forms and fetch() must send it back."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def init_csrf(app):
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def _verify_csrf():
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not hmac.compare_digest(str(sent), expected):
                abort(400, description="csrf")


# ------------------------------------------------------------------ headers
def init_security_headers(app):
    @app.after_request
    def _headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        # No inline scripts or styles are used, so a strict policy is possible.
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
            "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
        )
        if request.path.startswith(("/admin", "/api")):
            resp.headers["Cache-Control"] = "no-store"
        return resp


# ------------------------------------------------------------------ rate limiting
class RateLimiter:
    """Tiny in-memory sliding-window limiter (fine for one server process)."""

    def __init__(self):
        self._hits = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key, window, now):
        q = self._hits[key]
        while q and now - q[0] > window:
            q.popleft()
        return q

    def allow(self, key, limit, window):
        """Record a hit; return False when the limit is already reached."""
        now = time.monotonic()
        with self._lock:
            q = self._prune(key, window, now)
            if len(q) >= limit:
                return False
            q.append(now)
            return True

    def count(self, key, window):
        now = time.monotonic()
        with self._lock:
            return len(self._prune(key, window, now))

    def add(self, key):
        with self._lock:
            self._hits[key].append(time.monotonic())

    def reset(self, key):
        with self._lock:
            self._hits.pop(key, None)


def limiter():
    return current_app.extensions["limiter"]


def client_ip():
    return request.remote_addr or "unknown"


# ------------------------------------------------------------------ admin guard
def current_admin():
    admin_id = session.get("admin_id")
    return models.get_admin(admin_id) if admin_id else None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_admin() is None:
            session.pop("admin_id", None)
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def safe_next(target, default="/"):
    """Only allow redirects to paths on this same site (prevents open redirects)."""
    if (target and target.startswith("/") and not target.startswith("//")
            and "\\" not in target and "\n" not in target and "\r" not in target):
        return target
    return default
