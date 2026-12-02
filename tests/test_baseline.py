"""Phase 1 features must still work."""
def test_home_has_six_cards(client):
    r = client.get("/")
    assert r.status_code == 200 and r.data.count(b"<article") == 6

def test_books_lists_all_31(client):
    assert client.get("/books").data.count(b"<article") == 31

def test_search_python(client):
    r = client.get("/books?q=python")
    assert b"Python Crash Course" in r.data and r.data.count(b"<article") == 1

def test_no_results_message(client):
    r = client.get("/books?q=zzzxxxqqq")
    assert r.status_code == 200 and r.data.count(b"<article") == 0

def test_card_shows_shelf_and_status(client):
    r = client.get("/books?q=Tanenbaum")
    assert b"A-03" in r.data and b"B-04" in r.data

def test_book_detail_and_404(client):
    assert client.get("/books/1").status_code == 200
    assert client.get("/books/99999").status_code == 404
