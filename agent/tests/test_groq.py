"""The Groq backend (OpenAI-compatible, free tier): same strict-JSON contract, images as data URLs, max 3."""
import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pydantic import BaseModel

from a11y_agent import llm
from a11y_agent.harness import Budget, Log


class Out(BaseModel):
    alt: str


def test_groq_retry_then_valid(monkeypatch):
    calls = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            calls.append((self.path, self.headers.get("authorization"), body))
            text = "nope" if len(calls) == 1 else json.dumps({"alt": "Logo de l'université"})
            data = json.dumps({"choices": [{"message": {"role": "assistant", "content": text}}],
                               "usage": {"total_tokens": 42}}).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "A11Y_MODEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "gsk-test")
    monkeypatch.setenv("A11Y_LLM_BASE_URL", f"http://127.0.0.1:{srv.server_address[1]}")
    img = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "AAAA"}}
    out = asyncio.run(llm.ask_json(Out, "sys", [{"type": "text", "text": "Describe"}] + [img] * 5,
                                   Budget("t", 30, 10_000, 3), Log("test")))
    assert out.alt.startswith("Logo") and len(calls) == 2
    path, auth, body = calls[0]
    assert path == "/chat/completions" and auth == "Bearer gsk-test"
    assert body["model"] == llm.GROQ_DEFAULT and body["response_format"] == {"type": "json_object"}
    assert body["messages"][0]["role"] == "system"
    parts = body["messages"][1]["content"]
    assert sum(p["type"] == "image_url" for p in parts) == 3, "the vision model takes at most 3 images"
    assert parts[1]["image_url"]["url"] == "data:image/png;base64,AAAA"
    assert llm.provider() == "groq"


def test_refused_claude_key_hands_over_to_groq(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "bad")
    monkeypatch.setenv("GROQ_API_KEY", "gsk-test")
    monkeypatch.setitem(llm.SPENT, "dead_key", 1)
    assert llm.provider() == "groq"
    monkeypatch.setitem(llm.SPENT, "dead_key", 0)
    assert llm.provider() == "anthropic"
