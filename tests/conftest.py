import io
import pytest
from werkzeug.security import generate_password_hash

from library import create_app, models
from library.db import init_db
from library.services import search as search_service


@pytest.fixture()
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.db"),
        "EMBEDDING_BACKEND": "hash",        # offline test encoder (not the real neural model)
        "EMBEDDING_MODEL": "test",
        "SEARCH_MIN_SCORE": 0.2,
        "PDF_MIN_SCORE": 0.08,
        "GEMINI_API_KEY": "",
        "SECRET_KEY": "test-secret-key",
    })
    with app.app_context():
        init_db()
        models.create_admin("admin", generate_password_hash("correct-horse-1"))
    search_service.reset_cache()
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


def csrf(client):
    """Give the test client a CSRF token and return it."""
    with client.session_transaction() as s:
        s["csrf_token"] = "tok"
    return {"X-CSRF-Token": "tok"}


@pytest.fixture()
def h(client):
    return csrf(client)


@pytest.fixture()
def admin_client(app):
    c = app.test_client()
    csrf(c)
    r = c.post("/admin/login", data={"username": "admin", "password": "correct-horse-1", "csrf_token": "tok"})
    assert r.status_code == 302
    with c.session_transaction() as s:
        s["csrf_token"] = "tok"
    return c


def make_pdf(pages):
    """Build a small text PDF; pages is a list of strings."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for text in pages:
        y = 800
        for line in text.split("\n"):
            c.drawString(50, y, line)
            y -= 16
        c.showPage()
    c.save()
    return buf.getvalue()
