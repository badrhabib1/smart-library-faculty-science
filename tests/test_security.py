from tests.conftest import csrf

def test_security_headers(client):
    r = client.get("/")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "script-src 'self'" in r.headers["Content-Security-Policy"]

def test_no_inline_scripts_in_pages(client):
    for url in ["/", "/books", "/assistant", "/pdf"]:
        html = client.get(url).data.decode()
        assert "onclick=" not in html and "<script>" not in html

def test_api_post_without_csrf_rejected(client):
    r = client.post("/api/chat", json={"message": "hi"})
    assert r.status_code == 400 and "error" in r.get_json()

def test_sql_injection_in_search_is_harmless(client, app):
    for payload in ["'; DROP TABLE books;--", "\" OR 1=1 --", "%' OR '1'='1"]:
        assert client.get("/books", query_string={"q": payload}).status_code == 200
    assert client.get("/books").data.count(b"<article") == 31

def test_sql_injection_in_login(client):
    csrf(client)
    r = client.post("/admin/login", data={"username": "admin' --", "password": "x", "csrf_token": "tok"})
    assert r.status_code == 401

def test_xss_is_escaped(admin_client):
    admin_client.post("/admin/books/new", data={"title": "<script>alert(1)</script>", "author": "a", "description": "d",
        "category": "c", "subject": "s", "publication_year": "", "available": "1", "library_section": "x",
        "shelf_number": "1", "keywords": "", "csrf_token": "tok"})
    html = admin_client.get("/books").data.decode()
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html

def test_invalid_category_filter_ignored(client):
    assert client.get("/books?category=' OR 1=1").data.count(b"<article") == 31

def test_session_cookie_flags(client):
    c = client.get("/")
    cookie = c.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie

def test_status_endpoint_never_leaks_key(app):
    app.config["GEMINI_API_KEY"] = "SECRET-KEY-VALUE"
    body = app.test_client().get("/api/status").get_data(as_text=True)
    assert "SECRET-KEY-VALUE" not in body and '"gemini":true' in body.replace(" ", "")
    assert "SECRET-KEY-VALUE" not in app.test_client().get("/assistant").get_data(as_text=True)
