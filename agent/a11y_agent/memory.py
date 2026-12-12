"""Memory between attempts and between runs.

run_state.json   per finding: attempts [{diff, exact_error}] and status. Max 2 attempts;
                 the same error twice in a row stops the loop early ("needs human").
repo_memory.json brand palette (contrast fixes must pick the nearest compliant palette color),
                 project conventions, and refused fixes that must never be proposed again.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import REPORTS, ROOT

MAX_ATTEMPTS = 2
RUN_STATE = REPORTS / "run_state.json"
REPO_MEMORY = ROOT / ".a11y" / "repo_memory.json"


def _load(path: Path, default: Any) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _save(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


class RunState:
    def __init__(self, path: Path = RUN_STATE) -> None:
        self.path = path
        self.data: dict[str, Any] = _load(path, {})

    def entry(self, fid: str) -> dict[str, Any]:
        return self.data.setdefault(fid, {"attempts": [], "status": "open"})

    def record(self, fid: str, diff: str, error: str | None) -> None:
        self.entry(fid)["attempts"].append({"diff": diff, "exact_error": error})
        self.save()

    def fail_last(self, fid: str, error: str) -> None:
        """The verifier found the last attempt wrong: attach the exact error to it."""
        a = self.entry(fid)["attempts"]
        if a and a[-1]["exact_error"] is None:
            a[-1]["exact_error"] = error
        else:
            a.append({"diff": "", "exact_error": error})
        self.save()

    def last(self, fid: str) -> dict[str, Any] | None:
        a = self.entry(fid)["attempts"]
        return a[-1] if a else None

    def should_stop(self, fid: str) -> str | None:
        """Reason to stop retrying, or None."""
        a = self.entry(fid)["attempts"]
        if len(a) >= MAX_ATTEMPTS:
            return f"{MAX_ATTEMPTS} attempts used"
        if len(a) >= 2 and a[-1]["exact_error"] and a[-1]["exact_error"] == a[-2]["exact_error"]:
            return "same error twice"
        return None

    def set_status(self, fid: str, status: str, reason: str | None = None) -> None:
        e = self.entry(fid)
        e["status"] = status
        if reason:
            e["reason"] = reason
        self.save()

    def save(self) -> None:
        _save(self.path, self.data)


class RepoMemory:
    def __init__(self, path: Path = REPO_MEMORY) -> None:
        self.path = path
        self.data: dict[str, Any] = _load(path, {"palette": [], "conventions": [], "refused": []})

    @property
    def palette(self) -> list[str]:
        return self.data.get("palette", [])

    def refused(self, rule: str, file: str, signature: str) -> bool:
        return any(r["rule"] == rule and r["file"] == file and r["signature"] == signature for r in self.data["refused"])

    def refuse(self, rule: str, file: str, signature: str, why: str) -> None:
        if not self.refused(rule, file, signature):
            self.data["refused"].append({"rule": rule, "file": file, "signature": signature, "why": why})
            _save(self.path, self.data)


# --- WCAG contrast math (deterministic, no LLM) ---------------------------------------

def _rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def luminance(hex_color: str) -> float:
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in _rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def _distance(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b))) ** 0.5


def nearest_compliant(fg: str, bg: str, palette: list[str], min_ratio: float = 4.5) -> str | None:
    """Closest brand color (RGB distance to the current color) that meets min_ratio on bg."""
    ok = [c for c in palette if contrast(c, bg) >= min_ratio]
    return min(ok, key=lambda c: _distance(c, fg)) if ok else None


def css_hex(color: str) -> str | None:
    """'#abc' / '#aabbcc' / 'rgb(1, 2, 3)' → '#rrggbb'."""
    color = color.strip().lower()
    if re.fullmatch(r"#[0-9a-f]{3}", color):
        return "#" + "".join(c * 2 for c in color[1:])
    if re.fullmatch(r"#[0-9a-f]{6}", color):
        return color
    m = re.fullmatch(r"rgba?\((\d+),\s*(\d+),\s*(\d+).*\)", color)
    return "#%02x%02x%02x" % tuple(int(x) for x in m.groups()) if m else None
