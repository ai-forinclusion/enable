"""FIX: one fixer per FILE (all findings of that file), all files in parallel (asyncio).

Two backends:
  llm   — Claude proposes search/replace edits as strict JSON (FixerOutput), validated by pydantic.
  rules — deterministic fixes for well-understood patterns; used without ANTHROPIC_API_KEY.
Contrast is always deterministic: nearest brand-palette color that meets 4.5:1 (memory.py).
Each fixer returns a unified diff. Guardrails then check it; an edit that breaks a rule is
dropped on its own so one bad edit does not sink the others. Nothing touches the working tree:
the verifier (M3) applies diffs in a separate git worktree.
"""
from __future__ import annotations

import asyncio
import base64
import difflib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any, Literal

from . import REPORTS, ROOT, guardrails, llm
from .harness import BudgetExceeded, Log, assert_allowed, budget
from .memory import RepoMemory, RunState, contrast, css_hex, nearest_compliant
from .models import Edit, FileFix, Finding, FixerOutput

log = Log("fixer")

SYSTEM = """You are an accessibility fixer working on ONE source file of a React + TypeScript app.
You get the file with line numbers and the accessibility findings located in it.
Return the smallest edits that fix them, as exact search/replace pairs.
HARD RULES (a program rejects any edit that breaks them):
- Only change or add JSX ATTRIBUTES, or rename an element, among these renames only:
  <div>/<span> → <button type="button"> / <a> / <label>;
  a non-interactive <div> → a landmark <main> / <header> / <nav> / <footer> / <aside> / <section aria-label="…">
  (fixes "landmark-one-main" and "region": pick the div that already wraps that content; at most ONE <main> per page);
  <h1>…<h6> → another heading level (fixes "heading-order" / "page-has-heading-one": no skipped levels).
- A success or error message that is not announced ("status-not-announced"): add role="status" (or role="alert" for
  errors) to the element that shows it, which must already exist when the page loads.
- Never add or remove elements, never change visible text, event handlers (onClick…), imports or JS logic.
- Never use aria-hidden on focusable elements, role="presentation"/"none" on interactive ones, or tabIndex > 0.
- Prefer native semantics over ARIA. Attribute values must be string literals.
- Write alt texts and labels in the language of the page (French for French pages, Arabic for Arabic pages).
  alt text says what the image MEANS for the task, never "image of", never a file name.
- If a finding needs a product decision, put it in "skipped" with a short reason instead of guessing."""


# --- edit plumbing ---------------------------------------------------------------------

def apply_edits(text: str, edits: list[Edit]) -> tuple[str, list[str]]:
    """Apply search/replace edits anchored near their line. Returns (new_text, errors)."""
    errors: list[str] = []
    spans: list[tuple[int, int, str]] = []
    line_starts = [0] + [m.end() for m in re.finditer("\n", text)]
    for e in edits:
        hits = [m.start() for m in re.finditer(re.escape(e.old), text)]
        near = [h for h in hits if abs(text.count("\n", 0, h) + 1 - e.line) <= 3]
        if len(near) != 1:
            errors.append(f"{e.finding_id}: `{e.old[:60]}` found {len(near)} times near line {e.line}")
            continue
        s = near[0]
        if any(s < b and s + len(e.old) > a for a, b, _ in spans):
            errors.append(f"{e.finding_id}: overlaps another edit")
            continue
        spans.append((s, s + len(e.old), e.new))
    del line_starts
    for a, b, new in sorted(spans, reverse=True):
        text = text[:a] + new + text[b:]
    return text, errors


def unified(file: str, before: str, after: str) -> str:
    return "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), f"a/{file}", f"b/{file}"))


def numbered(text: str) -> str:
    return "\n".join(f"{i:>4}| {l}" for i, l in enumerate(text.splitlines(), 1))


# --- deterministic fixes ---------------------------------------------------------------

def _line(text: str, n: int) -> str:
    return text.splitlines()[n - 1]


def contrast_edit(f: Finding, text: str, mem: RepoMemory) -> Edit | None:
    c = f.data.get("contrast") or {}
    fg, bg = css_hex(c.get("fgColor") or ""), css_hex(c.get("bgColor") or "")
    if not (fg and bg and f.line):
        return None
    need = float(str(c.get("expectedContrastRatio") or "4.5:1").split(":")[0])
    new = nearest_compliant(fg, bg, mem.palette, need)
    line = _line(text, f.line)
    m = re.search(r"(?<![-\w])color\s*:\s*([^;]+);", line)
    if not (new and m):
        return None
    return Edit(finding_id=f.id, line=f.line, old=m.group(0), new=f"color: {new};",
                why=f"{m.group(1).strip()} on {bg} = {contrast(fg, bg):.2f}:1 → nearest brand color {new} = {contrast(new, bg):.2f}:1 (≥ {need}:1)")


SYMBOL_NAMES = {s: {"fr": "Fermer", "ar": "إغلاق", "en": "Close"} for s in ("×", "✕", "✖", "X", "x")}


def tag_end(text: str, start: int) -> int:
    """Index just after the `>` closing the JSX tag that starts at `start` (skips `>` inside quotes and {…})."""
    depth, quote, i = 0, "", start
    while i < len(text):
        c = text[i]
        if quote:
            quote = "" if c == quote else quote
        elif c in "\"'`":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == ">" and depth == 0:
            return i + 1
        i += 1
    return -1


def element_span(text: str, start: int, name: str) -> tuple[int, int, int] | None:
    """(open_end, close_start, end) of the <name …>…</name> element starting at `start`, nesting-aware; None if self-closing/unbalanced."""
    open_end = tag_end(text, start)
    if open_end < 0 or text[open_end - 2] == "/":
        return None
    depth, i = 1, open_end
    pat = re.compile(rf"<{name}\b|</{name}\s*>")
    while (m := pat.search(text, i)):
        if m.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                return open_end, m.start(), m.end()
            i = m.end()
        else:
            e = tag_end(text, m.start())
            if e < 0:
                return None
            depth += text[e - 2] != "/"
            i = e
    return None


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()).strip("-")


def is_jsx(file: str | None) -> bool:
    return (file or "").endswith((".jsx", ".tsx", ".js", ".ts"))


# Design decisions, not code fixes: never handed to the LLM.
HUMAN_ONLY = {"motion-ignores-reduce", "bypass-blocks", "text-all-caps", "text-small"}


def rule_edits(f: Finding, text: str) -> list[Edit] | str:
    """Edits for one finding, or a reason it needs the LLM / a human."""
    if f.line is None:
        return "finding not located in the source"
    ln: int = f.line
    line = _line(text, ln)
    if f.rule == "clickable-not-focusable":
        m = re.search(r"<(div|span)\b", line)
        if not m:
            return "clickable element is not a <div>/<span> on this line: needs the LLM fixer"
        start = sum(len(x) + 1 for x in text.split("\n")[: ln - 1]) + m.start()
        span = element_span(text, start, m.group(1))
        if not span:
            return "clickable element is not a balanced <div>/<span>: needs the LLM fixer"
        open_end, close_start, end = span
        inner = text[open_end:close_start]
        label = ""
        if inner.strip() in SYMBOL_NAMES:   # "×" alone is read "multiplication sign": give it a real name
            label = f' aria-label="{SYMBOL_NAMES[inner.strip()].get(f.data.get("page_lang") or "fr", "Fermer")}"'
        opening = '<button type="button"' + text[start + 1 + len(m.group(1)): open_end - 1] + label + ">"
        return [Edit(finding_id=f.id, line=ln, old=text[start:end], new=opening + inner + "</button>",
                     why="Native <button>: reachable with Tab, activated with Enter/Space, announced as a button.")]
    if f.rule in ("label", "select-name"):
        tag = re.search(r"<(input|select|textarea)\b", line)
        if not tag:
            return "field is not an <input>/<select>/<textarea> on this line: needs the LLM fixer"
        lines = text.splitlines()
        idm = re.search(r'\bid="([^"]+)"', line)
        anchor = line[tag.start():][:40]  # unique enough to anchor; we only insert right after the tag name
        for back in range(1, 4):
            prev = lines[ln - 1 - back] if ln - 1 - back >= 0 else ""
            if re.search(r"<(input|select|textarea)\b", prev):
                break   # reached the previous field: any text above belongs to it
            # 1. visible text in a <div>/<span>/<label>: make it a real <label htmlFor>
            m = re.search(r"<(div|span|label)(\s[^>{]*)?>([^<{]+)</\1>", prev)
            if m and not re.search(r"\b(htmlFor|for)=", m.group(2) or ""):
                fid_ = idm.group(1) if idm else (_slug(m.group(3)) or f"{Path(f.file or 'x').stem.lower()}-{ln}")
                for_ = "htmlFor" if is_jsx(f.file) else "for"
                out = [Edit(finding_id=f.id, line=ln - back, old=m.group(0),
                            new=f'<label{m.group(2) or ""} {for_}="{fid_}">{m.group(3)}</label>',
                            why="Native <label htmlFor>: the visible text names the field, and clicking it focuses the field.")]
                if not idm:
                    out.append(Edit(finding_id=f.id, line=ln, old=anchor, new=anchor.replace(tag.group(0), f'{tag.group(0)} id="{fid_}"', 1),
                                    why=f"Field named by its visible label « {m.group(3).strip()} »."))
                return out
            # 2. visible text in another element (<p>, <strong>, <h3>…): point the field at it with aria-labelledby
            m = re.search(r"<(p|strong|b|em|h[1-6]|legend|dt)(\s[^>{]*)?>([^<{]+)</\1>", prev)
            if m:
                lid = re.search(r'\bid="([^"]+)"', m.group(2) or "")
                lab = lid.group(1) if lid else (_slug(m.group(3)) or f"{Path(f.file or 'x').stem.lower()}-{ln}") + "-label"
                out = [] if lid else [Edit(finding_id=f.id, line=ln - back, old=m.group(0),
                                           new=f'<{m.group(1)}{m.group(2) or ""} id="{lab}">{m.group(3)}</{m.group(1)}>',
                                           why="Give the visible label an id so the field can point at it.")]
                out.append(Edit(finding_id=f.id, line=ln, old=anchor, new=anchor.replace(tag.group(0), f'{tag.group(0)} aria-labelledby="{lab}"', 1),
                                why=f"Field named by its visible text « {m.group(3).strip()} »."))
                return out
        return "no visible label next to the field: needs the LLM fixer"
    if f.rule in ("lang-mismatch", "dir-missing", "html-has-lang", "html-lang-valid"):
        m = re.search(r"<(main|body|html)\b", line)
        if not m:
            return "content root is not a <main>/<body>/<html> on this line"
        lang = f.data.get("content_lang", "ar")
        open_tag = line[m.start(): (tag_end(line, m.start()) if tag_end(line, m.start()) > 0 else m.end())]
        if re.search(r'\s(lang|dir)="', open_tag):   # replace the wrong values instead of adding duplicates
            new = re.sub(r'\s(lang|dir)="[^"]*"', "", open_tag)
            new = new.replace(m.group(0), f'{m.group(0)} lang="{lang}"' + (' dir="rtl"' if lang == "ar" else ""), 1)
            return [Edit(finding_id=f.id, line=ln, old=open_tag, new=new,
                         why=f"Declare the content language ({lang}) and direction so screen readers switch voice.")]
        attrs = f'lang="{lang}"' + (' dir="rtl"' if lang == "ar" else "")
        return [Edit(finding_id=f.id, line=ln, old=m.group(0), new=f"{m.group(0)} {attrs}",
                     why=f"Declare the content language ({lang}) and direction so screen readers switch voice.")]
    if f.rule == "status-not-announced":
        m = re.search(r"<(p|div|span|output)\b", line)
        if not m:
            return "message element not found on this line"
        return [Edit(finding_id=f.id, line=ln, old=m.group(0), new=f'{m.group(0)} role="status"',
                     why="Status message region: confirmations and errors are read aloud without moving focus.")]
    if f.rule == "keyboard-trap":
        if not is_jsx(f.file):
            return "keyboard trap in an HTML template: the Escape handler rule is JSX-only, human fix"
        close = sorted(set(re.findall(r"onClick=\{(\w*[Cc]lose\w*)\}", text)))
        if len(close) != 1:
            return "keyboard trap: no single close function (onClick={…close…}) to call on Escape: human fix"
        m = re.search(r"onKeyDown=(\{\w+\})", line)
        if m:
            return [Edit(finding_id=f.id, line=ln, old=m.group(0), new="onKeyDown=" + guardrails.escape_key_handler(close[0], m.group(1)),
                         why=f"Escape now closes the dialog with the existing {close[0]}(); every other key keeps the old handler.")]
        tag = re.search(r"<(div|section|dialog)\b", line)
        if not tag or "onKeyDown" in line:
            return "keyboard trap: dialog element not found on this line: human fix"
        return [Edit(finding_id=f.id, line=ln, old=tag.group(0), new=f"{tag.group(0)} onKeyDown=" + guardrails.escape_key_handler(close[0], None),
                     why=f"Escape now closes the dialog with the existing {close[0]}().")]
    if f.rule == "text-justified":
        m = re.search(r"text-align\s*:\s*justify", line)
        if not m:
            return "text-align: justify not found on this line (inline style or inherited): human fix"
        return [Edit(finding_id=f.id, line=ln, old=m.group(0), new="text-align: start",
                     why="Aligned to the start of the line: even word spacing, no rivers of white (dyslexia).")]
    if f.rule == "line-height-tight":
        m = re.search(r"line-height\s*:\s*[^;]+", line)
        if not m:
            return "line-height not set on this line: human fix"
        return [Edit(finding_id=f.id, line=ln, old=m.group(0), new="line-height: 1.5",
                     why="Line spacing 1.5: lines no longer run into each other (WCAG 1.4.8 guidance).")]
    if f.rule == "motion-ignores-reduce":
        return "moving content: needs a pause control or a reduced-motion style, a design choice: human fix"
    if f.rule in ("image-alt", "button-name", "link-name", "svg-img-alt", "input-image-alt"):
        return f"{f.rule} needs judgement (meaning of an image or icon): LLM fixer required"
    return f"{f.rule}: no safe rule fix (structure or content change): human fix"


# --- LLM prompt material ---------------------------------------------------------------

def _image_part(f: Finding) -> list[dict[str, Any]]:
    """For image findings, show the model the actual image (SVG source as text, rasters as images)."""
    m = re.search(r'src="([^"]+)"', f.element_html)
    if not m:
        return []
    app_dir = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))["app_dir"]
    p = ROOT / app_dir / "public" / m.group(1).lstrip("/")
    if not p.exists():
        return []
    if p.suffix == ".svg":
        return [{"type": "text", "text": f"Image {m.group(1)} (SVG source):\n{p.read_text(encoding='utf-8')[:4000]}"}]
    media = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(p.suffix)
    if not media:
        return []
    return [{"type": "text", "text": f"Image {m.group(1)}:"},
            {"type": "image", "source": {"type": "base64", "media_type": media, "data": base64.b64encode(p.read_bytes()).decode()}}]


def _prompt(file: str, text: str, findings: list[Finding], mem: RepoMemory, state: RunState) -> list[dict[str, Any]]:
    parts: list[dict[str, Any]] = [{"type": "text", "text": f"Project conventions: {mem.data.get('conventions')}\n\nFile {file}:\n{numbered(text)}"}]
    if not is_jsx(file):
        parts.append({"type": "text", "text": "This file is an HTML template (plain HTML or Angular), not JSX: the same rules apply to its "
                      "HTML attributes; write class= and for= (not className/htmlFor), and never touch (event) handlers, "
                      "[bindings], *directives or {{ interpolations }}."})
    for f in findings:
        parts.append({"type": "text", "text": (
            f"Finding {f.id}: rule {f.rule} (WCAG {', '.join(f.wcag)}), impact {f.impact}, line {f.line}, pages {f.pages}.\n"
            f"{f.help}\nRendered element: {f.element_html}")})
        parts += _image_part(f)
        last = state.last(f.id)
        if last:
            parts.append({"type": "text", "text": f"Your previous attempt for {f.id} FAILED.\nDiff:\n{last['diff']}\nExact error: {last['exact_error']}\nDo not repeat it."})
    return parts


# --- one fixer per file ----------------------------------------------------------------

async def fix_file(file: str, findings: list[Finding], use_llm: bool, mem: RepoMemory, state: RunState,
                   overrides: dict[str, Any] | None = None) -> FileFix:
    assert_allowed(file)
    path = ROOT / file
    text = path.read_text(encoding="utf-8")
    b = budget("fixer", overrides)
    edits: list[Edit] = []
    skipped: list[dict[str, str]] = []
    todo: list[Finding] = []
    for f in findings:
        sig = f"{f.rule}@{f.line}"
        if mem.refused(f.rule, file, sig):
            skipped.append({"finding_id": f.id, "reason": "refused earlier by a human (repo memory)"})
        elif f.rule == "color-contrast":
            e = contrast_edit(f, text, mem)
            edits.append(e) if e else skipped.append({"finding_id": f.id, "reason": "no brand color meets the ratio"})
        else:
            todo.append(f)
    # Deterministic rules first (free, reproducible); the LLM only gets what rules cannot do
    # (alt text, icon names…) or a rule fix the verifier already refused once.
    llm_todo: list[Finding] = []
    for f in todo:
        r = rule_edits(f, text)
        if isinstance(r, list) and r and not (state.last(f.id) or {}).get("exact_error"):
            edits += r
        elif use_llm and f.rule not in HUMAN_ONLY:
            llm_todo.append(f)
        else:
            skipped.append({"finding_id": f.id, "reason": r if isinstance(r, str) else "rule fix already refused"})
    backend: Literal["llm", "rules", "rules+llm"] = "rules+llm" if llm_todo else "rules"
    error = None
    by_llm: set[str] = set()
    if llm_todo:
        try:
            b.attempt()
            out = await llm.ask_json(FixerOutput, SYSTEM, _prompt(file, text, llm_todo, mem, state), b, log)
            edits += out.edits
            by_llm = {e.finding_id for e in out.edits}
            skipped += out.skipped
        except (llm.LLMFailed, BudgetExceeded) as e:
            error = str(e)
            skipped += [{"finding_id": f.id, "reason": f"LLM fixer failed: {e}"} for f in llm_todo]
        except Exception as e:  # network, auth…: report, never crash the run
            error = f"{type(e).__name__}: {e}"
            skipped += [{"finding_id": f.id, "reason": f"LLM fixer error: {error[:200]}"} for f in llm_todo]

    # Merge identical edits (lang + dir on the same <main>), then guardrails per finding.
    uniq: dict[tuple[int, str], Edit] = {}
    merged: dict[str, list[str]] = defaultdict(list)   # kept finding id -> other findings it also fixes
    for ed in edits:
        first = uniq.setdefault((ed.line, ed.old), ed)
        if first is not ed and ed.finding_id != first.finding_id and ed.new == first.new:
            merged[first.finding_id].append(ed.finding_id)
    edits = list(uniq.values())
    kept: list[Edit] = []
    rejected: list[dict[str, Any]] = []
    for fid in dict.fromkeys(e.finding_id for e in edits):
        group = [e for e in edits if e.finding_id == fid]
        trial, errs = apply_edits(text, kept + group)
        verdict: dict[str, Any] = {"ok": False, "stage": "apply", "problems": errs} if errs else {**guardrails.check(file, text, trial), "stage": "guardrails"}
        if verdict["ok"]:
            kept += group
        else:
            rejected.append({"finding_id": fid, "stage": verdict["stage"], "problems": verdict["problems"]})
            problems: list[Any] = verdict["problems"]
            state.record(fid, unified(file, text, apply_edits(text, group)[0]), "; ".join(str(x) for x in problems))
    after, _ = apply_edits(text, kept)
    diff = unified(file, text, after) if kept else ""
    fixed = list(dict.fromkeys([e.finding_id for e in kept] + [m for e in kept for m in merged.get(e.finding_id, [])]))
    for fid in fixed:
        state.record(fid, diff, None)
    final = guardrails.check(file, text, after) if kept else {"ok": False, "problems": ["no edit kept"]}
    log("file_fixed", file=file, backend=backend, edits=len(kept), rejected=len(rejected), skipped=len(skipped))
    return FileFix(file=file, backend=backend, findings=[f.id for f in findings], fixed=fixed, also={k: v for k, v in merged.items() if k in {e.finding_id for e in kept}}, diff=diff, edits=kept,
                   skipped=skipped, guardrails={"final": final, "rejected": rejected}, error=error,
                   by_llm=[i for i in fixed if i in by_llm])


async def fix_all(findings: list[Finding], use_llm: bool | None = None, overrides: dict[str, Any] | None = None) -> list[FileFix]:
    use_llm = llm.enabled() if use_llm is None else use_llm
    mem, state = RepoMemory(), RunState()
    try:   # page language, so names given by rules speak the page's language
        langs = {p["id"]: p["lang"]["content_lang"] for p in json.loads((REPORTS / "scan.json").read_text(encoding="utf-8"))["pages"]}
    except Exception:
        langs = {}
    for f in findings:
        pl = [langs[p] for p in f.pages if p in langs]
        if pl:
            f.data.setdefault("page_lang", pl[0])
    by_file: dict[str, list[Finding]] = defaultdict(list)
    for f in findings:
        if f.status == "located" and f.file:
            if state.should_stop(f.id):
                state.set_status(f.id, "needs_human", state.should_stop(f.id))
                continue
            by_file[f.file].append(f)
    return list(await asyncio.gather(*(fix_file(file, fs, use_llm, mem, state, overrides) for file, fs in by_file.items())))
