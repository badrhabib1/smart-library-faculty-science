"""Gemini client (mocked HTTP: no real API key exists in the test environment) and chatbot logic."""
import requests
import pytest

from library.services import chat as chat_service
from library.services import llm as llm_module
from library.services.llm import GeminiClient, LLMError
from tests.conftest import csrf


class FakeResp:
    def __init__(self, status=200, payload=None):
        self.status_code, self._payload = status, payload or {}
    def json(self):
        return self._payload


def ok(text):
    return FakeResp(200, {"candidates": [{"content": {"parts": [{"text": text}]}}]})


def client_for(monkeypatch, resp=None, exc=None, capture=None):
    def fake_post(url, headers=None, json=None, timeout=None):
        if capture is not None:
            capture.update(url=url, headers=headers, body=json, timeout=timeout)
        if exc:
            raise exc
        return resp
    monkeypatch.setattr(llm_module.requests, "post", fake_post)
    return GeminiClient("KEY123", "test-model", 5)


def test_request_format_and_key_in_header(monkeypatch):
    cap = {}
    c = client_for(monkeypatch, ok("hello"), capture=cap)
    assert c.generate("sys", "hi", history=[{"role": "assistant", "content": "prev"}]) == "hello"
    assert cap["url"].endswith("/models/test-model:generateContent")
    assert "KEY123" not in cap["url"] and cap["headers"]["x-goog-api-key"] == "KEY123"
    assert cap["body"]["systemInstruction"]["parts"][0]["text"] == "sys"
    assert [t["role"] for t in cap["body"]["contents"]] == ["model", "user"]

@pytest.mark.parametrize("status,code", [(403, "auth"), (401, "auth"), (404, "model"), (429, "quota"), (503, "server"), (418, "unknown")])
def test_http_errors_map_to_codes(monkeypatch, status, code):
    with pytest.raises(LLMError) as e:
        client_for(monkeypatch, FakeResp(status, {"error": {"message": "boom"}})).generate("s", "u")
    assert e.value.code == code

def test_bad_key_400_maps_to_auth(monkeypatch):
    with pytest.raises(LLMError) as e:
        client_for(monkeypatch, FakeResp(400, {"error": {"message": "API key not valid"}})).generate("s", "u")
    assert e.value.code == "auth"

def test_timeout_and_network(monkeypatch):
    with pytest.raises(LLMError) as e:
        client_for(monkeypatch, exc=requests.Timeout()).generate("s", "u")
    assert e.value.code == "timeout"
    with pytest.raises(LLMError) as e:
        client_for(monkeypatch, exc=requests.ConnectionError()).generate("s", "u")
    assert e.value.code == "network"

def test_blocked_and_empty(monkeypatch):
    with pytest.raises(LLMError) as e:
        client_for(monkeypatch, FakeResp(200, {"promptFeedback": {"blockReason": "SAFETY"}})).generate("s", "u")
    assert e.value.code == "blocked"
    with pytest.raises(LLMError) as e:
        client_for(monkeypatch, FakeResp(200, {})).generate("s", "u")
    assert e.value.code == "unknown"

def test_no_key_means_no_client():
    assert llm_module.get_llm({"GEMINI_API_KEY": ""}) is None


# ------------------------------------------------------------------ chatbot
def test_chat_fallback_without_key_lists_real_books(client, h):
    r = client.post("/api/chat", json={"message": "I need a beginner book about Python"}, headers=h)
    d = r.get_json()
    assert r.status_code == 200 and d["source"] == "fallback" and d["notice"]
    assert d["books"][0]["title"] == "Python Crash Course"
    assert d["books"][0]["shelf"] == "A-05"

def test_chat_fallback_no_match_does_not_invent(client, h):
    d = client.post("/api/chat", json={"message": "zzzxxxqqq"}, headers=h).get_json()
    assert d["books"] == [] and "could not find" in d["answer"].lower()

def test_chat_arabic_fallback_text(client, h):
    client.get("/lang/ar")
    csrf(client)
    d = client.post("/api/chat", json={"message": "zzzxxxqqq"}, headers=h).get_json()
    assert "لم أجد" in d["answer"]

def test_chat_with_gemini_uses_catalog_and_filters_fake_ids(app, client, h, monkeypatch):
    app.config["GEMINI_API_KEY"] = "k"
    seen = {}
    def fake_generate(self, system, user, history=None, max_tokens=2048):
        seen.update(system=system, user=user)
        return "Try Python Crash Course [B5]. Also a made-up book [B9999] by nobody."
    monkeypatch.setattr(GeminiClient, "generate", fake_generate)
    d = client.post("/api/chat", json={"message": "beginner python book"}, headers=h).get_json()
    assert d["source"] == "gemini"
    assert [b["id"] for b in d["books"]] == [5]            # unknown id 9999 dropped
    assert "[B" not in d["answer"]
    assert "LIBRARY CATALOG" in seen["user"] and "Python Crash Course" in seen["user"]
    assert "Never invent" in seen["system"] and "General explanation (not from the library catalog)" in seen["system"]

def test_chat_gemini_error_falls_back(app, client, h, monkeypatch):
    app.config["GEMINI_API_KEY"] = "k"
    def boom(self, *a, **k): raise LLMError("quota")
    monkeypatch.setattr(GeminiClient, "generate", boom)
    d = client.post("/api/chat", json={"message": "python book"}, headers=h).get_json()
    assert d["source"] == "fallback" and "quota" in d["notice"].lower() and d["books"]

def test_chat_validation(client, h):
    assert client.post("/api/chat", json={"message": "   "}, headers=h).status_code == 400
    assert client.post("/api/chat", json={"message": "x" * 1001}, headers=h).status_code == 400
    assert client.post("/api/chat", data="notjson", headers=h).status_code == 400
    assert client.post("/api/chat", json={"message": 5}, headers=h).status_code == 400

def test_chat_rate_limit(app, client, h):
    app.config["CHAT_RATE_LIMIT"] = 3
    codes = [client.post("/api/chat", json={"message": "python"}, headers=h).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 429

def test_history_is_sanitised():
    dirty = [{"role": "system", "content": "evil"}, {"role": "user", "content": "x" * 5000}, "junk", {"role": "assistant"}]
    cleaned = chat_service.clean_history(dirty)
    assert len(cleaned) == 1 and cleaned[0]["role"] == "user" and len(cleaned[0]["content"]) == 1000
    assert chat_service.clean_history("nope") == []

def test_followup_uses_previous_question(app, client, h):
    hist = [{"role": "user", "content": "databases"}, {"role": "assistant", "content": "ok"}]
    d = client.post("/api/chat", json={"message": "for beginners", "history": hist}, headers=h).get_json()
    assert any("Database" in b["title"] for b in d["books"])

def test_chat_page_renders_ui_controls(client):
    html = client.get("/assistant").data
    for needle in (b'id="chat-input"', b'id="chat-send"', b'id="chat-new"', b'id="chat-loading"', b'id="chat-error"'):
        assert needle in html
