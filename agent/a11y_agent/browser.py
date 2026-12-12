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
