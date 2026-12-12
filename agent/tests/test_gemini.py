"""The Gemini backend speaks the same strict-JSON contract: retry once, validated by pydantic."""
import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pydantic import BaseModel

from a11y_agent import llm
from a11y_agent.harness import Budget, Log


class Out(BaseModel):
    alt: str


def test_gemini_retry_then_valid(monkeypatch):
    calls = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            calls.append((self.path, self.headers.get("x-goog-api-key"), body))
            text = "nope" if len(calls) == 1 else json.dumps({"alt": "Logo de l'université"})
            data = json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}}],
                               "usageMetadata": {"totalTokenCount": 42}}).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("A11Y_MODEL", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "g-test")
    monkeypatch.setenv("A11Y_LLM_BASE_URL", f"http://127.0.0.1:{srv.server_address[1]}")
    content = [{"type": "text", "text": "Describe"},
               {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "AAAA"}}]
    out = asyncio.run(llm.ask_json(Out, "sys", content, Budget("t", 30, 10_000, 3), Log("test")))
    srv.shutdown()
    assert out.alt.startswith("Logo")
    assert llm.provider() == "gemini" and len(calls) == 2
    path, key, body = calls[1]
    assert path == "/models/gemini-flash-latest:generateContent" and key == "g-test"
    assert body["contents"][0]["parts"][1]["inline_data"]["mime_type"] == "image/png"
    assert "invalid" in body["contents"][2]["parts"][0]["text"]
