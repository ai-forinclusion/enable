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
- Only change or add JSX ATTRIBUTES, or rename <div>/<span> to <button type="button"> / <a>.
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


SYMBOL_NAMES = {s: {"fr": "Fermer", "ar": "إغلاق"} for s in ("×", "✕", "✖", "X", "x")}


def rule_edits(f: Finding, text: str) -> list[Edit] | str:
    """Edits for one finding, or a reason it needs the LLM / a human."""
    if f.line is None:
        return "finding not located in the source"
    ln: int = f.line
    line = _line(text, ln)
    if f.rule == "clickable-not-focusable":
        m = re.search(r"<div(\s[^>]*)?>([^<]*)</div>", line)
        if not m:
            return "clickable element spans several lines: needs the LLM fixer"
        label = ""
        if m.group(2).strip() in SYMBOL_NAMES:   # "×" alone is read "multiplication sign": give it a real name
            label = f' aria-label="{SYMBOL_NAMES[m.group(2).strip()][f.data.get("page_lang", "fr")]}"'
        return [Edit(finding_id=f.id, line=ln, old=m.group(0),
                     new=f'<button type="button"{m.group(1) or ""}{label}>{m.group(2)}</button>',
                     why="Native <button>: reachable with Tab, activated with Enter/Space, announced as a button.")]
    if f.rule in ("label", "select-name"):
        lines = text.splitlines()
        for back in range(1, 4):
            prev = lines[ln - 1 - back] if ln - 1 - back >= 0 else ""
            m = re.search(r'<div className="lbl">([^<]+)</div>', prev)
            if m:
                tag = re.match(r"\s*(<(input|select|textarea)\b)", line)
                if not tag:
                    break
                idm = re.search(r'\bid="([^"]+)"', line)
                slug = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", m.group(1).lower()).encode("ascii", "ignore").decode()).strip("-")
                fid_ = idm.group(1) if idm else (slug or f"{Path(f.file or 'x').stem.lower()}-{ln}")
                anchor = line.strip()[:40]  # unique enough to anchor; we only insert right after the tag name
                out = [Edit(finding_id=f.id, line=ln - back, old=m.group(0),
                            new=f'<label className="lbl" htmlFor="{fid_}">{m.group(1)}</label>',
                            why="Native <label htmlFor>: the visible text names the field, and clicking it focuses the field.")]
                if not idm:
                    out.append(Edit(finding_id=f.id, line=ln, old=anchor,
                                    new=anchor.replace(tag.group(1), f'{tag.group(1)} id="{fid_}"', 1),
                                    why=f"Field named by its visible label « {m.group(1).strip()} »."))
                return out
        return "no visible label next to the field: needs the LLM fixer"
    if f.rule in ("lang-mismatch", "dir-missing"):
        m = re.search(r"<main\b", line)
        if not m:
            return "content root is not a <main> on this line"
        lang = f.data.get("content_lang", "ar")
        attrs = f'lang="{lang}"' + (' dir="rtl"' if lang == "ar" else "")
        return [Edit(finding_id=f.id, line=ln, old="<main", new=f"<main {attrs}",
                     why=f"Declare the content language ({lang}) and direction so screen readers switch voice.")]
    if f.rule == "status-not-announced":
        m = re.search(r"<(p|div|span|output)\b", line)
        if not m:
            return "message element not found on this line"
        return [Edit(finding_id=f.id, line=ln, old=m.group(0), new=f'{m.group(0)} role="status"',
                     why="Status message region: confirmations and errors are read aloud without moving focus.")]
    if f.rule == "keyboard-trap":
        return "a trap needs JS (Escape handler / focus management): out of the guardrails, human fix — fixing the unreachable close control may already free the user"
    return f"{f.rule} needs judgement (meaning of an image or icon): LLM fixer required"


# --- LLM prompt material ---------------------------------------------------------------

def _image_part(f: Finding) -> list[dict[str, Any]]:
    """For image findings, show the model the actual image (SVG source as text, rasters as images)."""
    m = re.search(r'src="([^"]+)"', f.element_html)
    if not m:
        return []
    p = ROOT / "demo-app" / "public" / m.group(1).lstrip("/")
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
        elif use_llm:
            llm_todo.append(f)
        else:
            skipped.append({"finding_id": f.id, "reason": r if isinstance(r, str) else "rule fix already refused"})
    backend: Literal["llm", "rules", "rules+llm"] = "rules+llm" if llm_todo else "rules"
    error = None
    if llm_todo:
        try:
            b.attempt()
            out = await llm.ask_json(FixerOutput, SYSTEM, _prompt(file, text, llm_todo, mem, state), b, log)
            edits += out.edits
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
                   skipped=skipped, guardrails={"final": final, "rejected": rejected}, error=error)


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
