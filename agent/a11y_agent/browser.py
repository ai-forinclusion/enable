"""Chromium launcher: Playwright's own build, else a system Chrome/Edge (CHROME_PATH or common paths)."""
from __future__ import annotations

import os
from pathlib import Path

from playwright.async_api import Browser, Playwright

CANDIDATES = [
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


# Page helper used by every DOM snippet: where an element comes from in the source. The data-src tag when the
# build added one (React + babel-plugin-data-src); else "html:<opening tag>text", which the locator searches for
# in the source files (plain HTML, Angular templates, React built without the plugin, e.g. Next.js).
SRC_HELPER = """window.__src = (el) => { if (!el) return null;
  const host = el.closest('[data-src]'); if (host) return host.getAttribute('data-src');
  const h = el.outerHTML; return 'html:' + h.slice(0, h.indexOf('>') + 1) + (el.innerText || '').trim().slice(0, 60); };"""


async def launch(pw: Playwright) -> Browser:
    if os.environ.get("CHROME_PATH"):
        return await pw.chromium.launch(executable_path=os.environ["CHROME_PATH"])
    try:
        return await pw.chromium.launch()
    except Exception:
        for c in CANDIDATES:
            if Path(c).exists():
                return await pw.chromium.launch(executable_path=c)
        raise
