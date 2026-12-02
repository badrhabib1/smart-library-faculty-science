def test_default_is_rtl_arabic(client):
    r = client.get("/")
    assert b'dir="rtl"' in r.data and b'lang="ar"' in r.data
    assert "كلية العلوم".encode() in r.data


def test_switch_to_english_ltr(client):
    r = client.get("/lang/en?next=/books", follow_redirects=True)
    assert b'dir="ltr"' in r.data and b'lang="en"' in r.data
    assert b"Library catalog" in r.data


def test_switch_to_arabic_rtl(client):
    r = client.get("/lang/ar?next=/books", follow_redirects=True)
    assert b'dir="rtl"' in r.data and b'lang="ar"' in r.data
    assert "فهرس المكتبة".encode() in r.data


def test_language_redirect_is_not_open(client):
    r = client.get("/lang/en?next=https://evil.example")
    assert r.headers["Location"].endswith("/")
    r = client.get("/lang/en?next=//evil.example")
    assert "evil" not in r.headers["Location"]


def test_unknown_language_ignored(client):
    client.get("/lang/xx")
    assert b'lang="ar"' in client.get("/").data
