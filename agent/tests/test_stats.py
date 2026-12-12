"""Stats leave the CI only when asked, and only as numbers."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

from a11y_agent import stats


def _findings(*ids):
    return [SimpleNamespace(id=i, status="located") for i in ids]


def test_payload_is_numbers_only():
    scan = {"pages": [{"id": "a", "html": "<p>secret page text</p>"}], "walks": [{"success": False}, {"success": True}],
            "triage": {"counts": {"bloquant": 1}}}
    ver = {"units": [{"status": "kept", "finding_ids": ["f1"], "diff": "SECRET CODE"}, {"status": "dropped", "finding_ids": ["f2"]}],
           "resolved_by_other_fix": ["f3"], "after_scan": {"walks": [{"success": True}, {"success": True}]}}
    p = stats.payload("acme/app", scan, ver, _findings("f1", "f2", "f3", "f4"), 61.6)
    assert set(p) == set(stats.FIELDS)
    assert p == {**p, "issues": 4, "fixed": 2, "dropped": 1, "needs_human": 2, "blocking": 1, "pages": 1,
                 "walks": 2, "walks_ok_before": 1, "walks_ok_after": 2, "seconds": 62}
    text = json.dumps(p)
    assert "SECRET" not in text and "secret" not in text
    assert all(isinstance(v, int) or v is None for k, v in p.items() if k != "repo")


def test_off_without_url(monkeypatch):
    monkeypatch.delenv("A11Y_STATS_URL", raising=False)
    assert stats.send({"repo": "acme/app"}, "A11Y1.x.y") == "off"
    assert stats.send({}, "k", url="http://example.com/api/stats").startswith("refused")


def test_sends_bearer_key_and_never_raises():
    got = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            got["auth"] = self.headers["authorization"]
            got["body"] = json.loads(self.rfile.read(int(self.headers["content-length"])))
            self.send_response(201)
            self.end_headers()

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/api/stats"
    assert stats.send({"repo": "acme/app", "issues": 3}, "A11Y1.k.s", url=url) == "sent (201)"
    assert got == {"auth": "Bearer A11Y1.k.s", "body": {"repo": "acme/app", "issues": 3}}
    srv.server_close()
    assert stats.send({}, "k", url=url, timeout=1).startswith("not sent")
