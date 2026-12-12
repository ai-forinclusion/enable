"""Serve a built or plain-HTML site folder for the agent: `python -m a11y_agent.static_server <dir> <port>`.

/x → x, x.html or x/index.html; anything else → index.html (single-page apps: Angular, React builds)."""
from __future__ import annotations

import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Handler(SimpleHTTPRequestHandler):
    def send_head(self):  # type: ignore[no-untyped-def,unused-ignore]
        root = Path(self.directory)
        path = self.path.split("?", 1)[0].split("#", 1)[0].strip("/")
        if path and not (root / path).exists():
            for cand in (f"{path}.html", f"{path}/index.html", "index.html"):
                if (root / cand).is_file():
                    self.path = "/" + cand
                    break
        return super().send_head()

    def log_message(self, *args: object) -> None:
        pass


def main() -> None:
    folder, port = Path(sys.argv[1]).resolve(), int(sys.argv[2])
    ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(folder))).serve_forever()


if __name__ == "__main__":
    main()
