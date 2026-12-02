from library import models
from tests.conftest import csrf

NEW = {"title": "New Book", "author": "A. Author", "description": "About things.", "category": "Computer Science",
       "subject": "Testing", "publication_year": "2022", "available": "1", "library_section": "Section A - Computing",
       "shelf_number": "Z-1", "keywords": "test", "csrf_token": "tok"}

def test_admin_requires_login(client):
    for url in ["/admin/", "/admin/books/new", "/admin/books/1/edit"]:
        r = client.get(url)
        assert r.status_code == 302 and "/admin/login" in r.headers["Location"]

def test_delete_requires_login_and_csrf(client, app):
    csrf(client)
    r = client.post("/admin/books/1/delete", data={"csrf_token": "tok"})
    assert r.status_code == 302 and "/admin/login" in r.headers["Location"]
    with app.app_context():
        assert models.get_book(1) is not None

def test_wrong_password_rejected(client):
    csrf(client)
    r = client.post("/admin/login", data={"username": "admin", "password": "nope", "csrf_token": "tok"})
    assert r.status_code == 401

def test_login_lockout_after_failures(client):
    csrf(client)
    for _ in range(5):
        client.post("/admin/login", data={"username": "admin", "password": "bad", "csrf_token": "tok"})
    r = client.post("/admin/login", data={"username": "admin", "password": "correct-horse-1", "csrf_token": "tok"})
    assert r.status_code == 429

def test_password_is_hashed(app):
    with app.app_context():
        h = models.get_admin_by_username("admin")["password_hash"]
        assert "correct-horse-1" not in h and h.startswith(("scrypt:", "pbkdf2:"))

def test_dashboard_after_login(admin_client):
    r = admin_client.get("/admin/")
    assert r.status_code == 200 and b"31" in r.data

def test_add_edit_delete_book(admin_client, app):
    r = admin_client.post("/admin/books/new", data=NEW)
    assert r.status_code == 302
    with app.app_context():
        book = [b for b in models.get_all_books() if b["title"] == "New Book"][0]
        bid = book["id"]
    data = dict(NEW, title="Edited Title")
    assert admin_client.post(f"/admin/books/{bid}/edit", data=data).status_code == 302
    with app.app_context():
        assert models.get_book(bid)["title"] == "Edited Title"
    assert admin_client.post(f"/admin/books/{bid}/delete", data={"csrf_token": "tok"}).status_code == 302
    with app.app_context():
        assert models.get_book(bid) is None

def test_validation_errors(admin_client):
    bad = dict(NEW, title="", publication_year="abc")
    r = admin_client.post("/admin/books/new", data=bad)
    assert r.status_code == 200 and b"field-error" in r.data

def test_form_post_without_csrf_rejected(admin_client):
    r = admin_client.post("/admin/books/new", data={k: v for k, v in NEW.items() if k != "csrf_token"})
    assert r.status_code == 400

def test_logout(admin_client):
    assert admin_client.post("/admin/logout", data={"csrf_token": "tok"}).status_code == 302
    assert admin_client.get("/admin/").status_code == 302

def test_login_open_redirect_blocked(client):
    csrf(client)
    r = client.post("/admin/login?next=//evil.example", data={"username": "admin", "password": "correct-horse-1", "csrf_token": "tok"})
    assert "evil" not in r.headers["Location"]
