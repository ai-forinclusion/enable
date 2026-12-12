"""Coded guardrails: a fix is kept only if it changes WHAT a fix is allowed to change.

JSX/TSX files are parsed before and after with Babel (node subprocess, js/jsx_shape.mjs).
ALLOW: attribute changes; <div>/<span> renamed to <button>/<a>; CSS value changes.
REJECT: aria-hidden on a focusable element, role presentation/none on an interactive element,
tabIndex > 0, removed or added elements, changed visible text, any change to event handlers (one exception:
onKeyDown may become "Escape calls the existing close function, other keys keep the old handler"),
imports or JS logic, CSS that hides content or removes the focus outline, any path outside the allowlist.
No LLM is involved: these are hard rules.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from .harness import allowed

SHAPE = Path(__file__).parent / "js" / "jsx_shape.mjs"
FOCUSABLE = {"button", "a", "input", "select", "textarea", "summary"}
RENAMES = {("div", "button"), ("span", "button"), ("div", "a"), ("span", "a"), ("div", "label"), ("span", "label")}
# Structural renames (AI fixer): a generic <div> becomes a landmark (same display:block, no handlers lost),
# and a heading may change level. Fonts can change size: the verifier's layout check decides.
LANDMARKS = {"main", "header", "nav", "footer", "aside", "section"}
RENAMES |= {("div", t) for t in LANDMARKS} | {("section", "main"), ("article", "main")}
HEADINGS = {f"h{i}" for i in range(1, 7)}
RENAMES |= {(x, y) for x in HEADINGS for y in HEADINGS if x != y}
# Attributes whose value is program logic: changing them is never "just an attribute".
LOGIC_ATTRS = {"value", "checked", "defaultValue", "ref", "key", "dangerouslySetInnerHTML", "disabled", "href", "src"}
CSS_FORBIDDEN = [
    (r"display\s*:\s*none", "CSS hides content (display:none)"),
    (r"visibility\s*:\s*hidden", "CSS hides content (visibility:hidden)"),
    (r"(?<![-\w])outline\s*:\s*(none|0)\b", "CSS removes the focus outline"),
    (r"opacity\s*:\s*0(\.0+)?\s*(;|$)", "CSS makes content invisible (opacity:0)"),
    (r"font-size\s*:\s*0", "CSS hides text (font-size:0)"),
]


def shape(code: str, filename: str) -> dict[str, Any]:
    r = subprocess.run(["node", str(SHAPE)], input=json.dumps({"code": code, "filename": filename}),
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    if r.returncode != 0:
        return {"error": r.stderr.strip()[-500:]}
    return json.loads(r.stdout)


def _focusable(name: str, attrs: dict[str, Any]) -> bool:
    return name in FOCUSABLE or "tabIndex" in attrs


def escape_key_handler(close_fn: str, old: str | None) -> str:
    """The only handler a fix may write: Escape calls the dialog's existing close function, every other key keeps the old handler."""
    rest = f"; else {old[1:-1]}(e)" if old else ""
    return "{(e) => { if (e.key === 'Escape') " + close_fn + "()" + rest + " }}"


def escape_closes(old: dict[str, str], new: dict[str, str], close_fns: set[str]) -> bool:
    """True if the ONLY handler change is onKeyDown becoming escape_key_handler(...) around a close function already used by an onClick."""
    if {k: v for k, v in old.items() if k != "onKeyDown"} != {k: v for k, v in new.items() if k != "onKeyDown"}:
        return False
    prev = old.get("onKeyDown")
    if prev is not None and not re.fullmatch(r"\{\w+\}", prev):
        return False
    return any(new.get("onKeyDown") == escape_key_handler(fn, prev) for fn in close_fns)


def check_jsx(before: str, after: str, filename: str) -> list[str]:
    a, b = shape(before, filename), shape(after, filename)
    if "error" in b:
        return [f"after: {b['error']}"]
    if "error" in a:
        return [f"before: {a['error']}"]
    problems: list[str] = []
    close_fns = {h[1:-1] for e in a["elements"] for k, h in e["handlers"].items() if k == "onClick" and re.fullmatch(r"\{\w*[Cc]lose\w*\}", h)}
    if a["imports"] != b["imports"]:
        problems.append("imports changed")
    if a["logic"] != b["logic"]:
        problems.append("JS logic changed (code outside JSX)")
    if len(a["elements"]) != len(b["elements"]):
        problems.append(f"elements added or removed ({len(a['elements'])} → {len(b['elements'])})")
        return problems
    if sum(e["name"] == "main" for e in b["elements"]) > max(1, sum(e["name"] == "main" for e in a["elements"])):
        problems.append("more than one <main> in the file")
    for x, y in zip(a["elements"], b["elements"]):
        where = f"<{y['name']}> line {y['line']}"
        if x["name"] != y["name"]:
            if (x["name"], y["name"]) not in RENAMES:
                problems.append(f"{where}: element <{x['name']}> renamed to <{y['name']}> (not allowed)")
            elif y["name"] in LANDMARKS and (x["handlers"] or _focusable(x["name"], x["attrs"])):
                problems.append(f"{where}: an interactive <{x['name']}> may not become a landmark")
            elif y["name"] == "button" and y["attrs"].get("type", {}).get("value") != "button":
                problems.append(f"{where}: new <button> must have type=\"button\" (else it submits the form: logic change)")
        if x["text"] != y["text"]:
            problems.append(f"{where}: visible text changed")
        if x["handlers"] != y["handlers"] and not escape_closes(x["handlers"], y["handlers"], close_fns):
            problems.append(f"{where}: event handlers changed")
        for k in set(x["attrs"]) | set(y["attrs"]):
            old, new = x["attrs"].get(k), y["attrs"].get(k)
            if old == new:
                continue
            if k in LOGIC_ATTRS or k.startswith("..."):
                problems.append(f"{where}: attribute {k} carries logic and may not change")
            elif (old and old["kind"] == "expr") or (new and new["kind"] == "expr"):
                problems.append(f"{where}: attribute {k} uses a JS expression (only literal values may change)")
        attrs = y["attrs"]
        val = lambda k, attrs=attrs: (attrs.get(k) or {}).get("value", "").strip("'\"`").lower()
        if val("aria-hidden") == "true" and _focusable(y["name"], attrs):
            problems.append(f"{where}: aria-hidden on a focusable element")
        if val("role") in ("presentation", "none") and (_focusable(y["name"], attrs) or y["handlers"]):
            problems.append(f"{where}: role={val('role')} on an interactive element")
        if "tabIndex" in attrs:
            try:
                if int(attrs["tabIndex"]["value"].strip("'\"`")) > 0:
                    problems.append(f"{where}: tabIndex > 0")
            except ValueError:
                problems.append(f"{where}: non-literal tabIndex")
    return problems


def check_css(before: str, after: str) -> list[str]:
    added = set(after.splitlines()) - set(before.splitlines())
    problems = [msg for line in added for pat, msg in CSS_FORBIDDEN if re.search(pat, line)]
    if re.sub(r":[^;{}]+;", ":;", before) != re.sub(r":[^;{}]+;", ":;", after):
        problems.append("CSS structure changed (only property values may change)")
    return problems


def check(file: str, before: str, after: str) -> dict[str, Any]:
    """Return {ok, problems}. `file` is repo-relative."""
    if not allowed(file):
        return {"ok": False, "problems": [f"path outside allowlist: {file}"]}
    if before == after:
        return {"ok": False, "problems": ["no change"]}
    if file.endswith((".tsx", ".jsx", ".ts", ".js")):
        problems = check_jsx(before, after, file)
    elif file.endswith(".css"):
        problems = check_css(before, after)
    else:
        problems = [f"file type not allowed: {file}"]
    return {"ok": not problems, "problems": problems}
