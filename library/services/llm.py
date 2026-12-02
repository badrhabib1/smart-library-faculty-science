
"""Gemini API client (REST). Optional: the app works without it."""
import time
import requests

BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"


class LLMError(Exception):
    """code is one of: auth, model, quota, timeout, network, server, blocked, unknown."""

    def __init__(self, code, detail=""):
        super().__init__(code)
        self.code = code
        self.detail = detail


class GeminiClient:
    def __init__(self, api_key, model, timeout=25):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def generate(self, system_prompt, user_prompt, history=None, max_tokens=2048):
        contents = []

        for turn in history or []:
            role = "model" if turn["role"] == "assistant" else "user"
            contents.append({
                "role": role,
                "parts": [{"text": turn["content"]}]
            })

        contents.append({
            "role": "user",
            "parts": [{"text": user_prompt}]
        })

        body = {
            "systemInstruction": {
                "parts": [{"text": system_prompt}]
            },
            "contents": contents,
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": max_tokens
            },
        }

        url = f"{BASE_URL}/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key
        }

        for attempt in range(3):
            try:
                resp = requests.post(
                    url,
                    headers=headers,
                    json=body,
                    timeout=self.timeout,
                )

                if resp.status_code == 200:
                    return _extract_text(resp)

                if resp.status_code not in (500, 502, 503, 504):
                    raise LLMError(_error_code(resp), _safe_detail(resp))

                if attempt == 2:
                    raise LLMError(_error_code(resp), _safe_detail(resp))

            except requests.Timeout:
                if attempt == 2:
                    raise LLMError("timeout")

            except requests.ConnectionError:
                if attempt == 2:
                    raise LLMError("network")

            except requests.RequestException:
                raise LLMError("network")

            time.sleep(1 + attempt)


def _error_code(resp):
    status = resp.status_code
    detail = _safe_detail(resp).lower()

    if status in (401, 403) or "api key" in detail:
        return "auth"
    if status == 404:
        return "model"
    if status == 429:
        return "quota"
    if status >= 500:
        return "server"
    return "unknown"


def _safe_detail(resp):
    try:
        return str(resp.json().get("error", {}).get("message", ""))[:200]
    except Exception:
        return ""


def _extract_text(resp):
    try:
        data = resp.json()
    except ValueError:
        raise LLMError("unknown")

    candidates = data.get("candidates") or []

    if not candidates:
        if (data.get("promptFeedback") or {}).get("blockReason"):
            raise LLMError("blocked")
        raise LLMError("unknown")

    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(
        p.get("text", "")
        for p in parts
        if isinstance(p, dict)
    ).strip()

    if not text:
        raise LLMError(
            "blocked"
            if candidates[0].get("finishReason") == "SAFETY"
            else "unknown"
        )

    return text


def get_llm(config):
    """Return a client, or None when no API key is configured."""
    if not config.get("GEMINI_API_KEY"):
        return None

    return GeminiClient(
        config["GEMINI_API_KEY"],
        config["GEMINI_MODEL"],
        config["GEMINI_TIMEOUT"]
    )
