"""LOCATE: map each runtime finding (a DOM node) to file:line in the repo, without an LLM.

1. data-src="src/x.tsx:42" written by babel-plugin-data-src (CI/scan builds)
2. fallback: search src/ by the element's visible text, then its CSS class, then its id
   → exactly one match is accepted; 0 or >1 → "needs human".
Contrast findings are moved to the CSS declaration that sets the failing color.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path
from typing import Any

from . import REPORTS, ROOT
from .harness import Log
from .memory import css_hex
from .models import Finding

log = Log("locator")


def _src_dir(config: dict[str, Any]) -> Path:
    return ROOT / config["src_dir"]


def _rel(p: Path) -> str:
    return p.resolve().relative_to(ROOT.resolve()).as_posix()


def _fid(rule: str, file: str | None = None, line: int | None = None, extra: str = "") -> str:
    return rule + "-" + hashlib.sha1(f"{rule}|{file}|{line}|{extra}".encode()).hexdigest()[:8]


def _fid_at(rule: str, loc: tuple[str, int] | None, extra: str = "") -> str:
    return _fid(rule, loc[0] if loc else None, loc[1] if loc else None, extra)


def _from_data_src(data_src: str | None, src: Path) -> tuple[str, int] | None:
    if not data_src or ":" not in data_src:
        return None
    rel, _, line = data_src.rpartition(":")
    f = (src.parent / rel)
    if not f.exists() or not line.isdigit():
        return None
    lines = f.read_text(encoding="utf-8").splitlines()
    n = int(line)
    if not (1 <= n <= len(lines)) or "<" not in lines[n - 1]:
        return None
    return _rel(f), n


def _search(src: Path, needle: str) -> list[tuple[str, int]]:
    hits = []
    for f in sorted(src.rglob("*.[jt]sx")):
        for i, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if needle in l:
                hits.append((_rel(f), i))
    return hits


def _fallback(element_html: str, src: Path) -> tuple[tuple[str, int] | None, str]:
    text = html.unescape(re.sub(r"<[^>]+>", " ", element_html)).strip()
    cls = re.search(r'class="([^"]+)"', element_html)
    eid = re.search(r'id="([^"]+)"', element_html)
    tries = [("text", text.split("  ")[0][:40])] if len(text) >= 3 else []
    if cls:
        tries.append(("class", f'className="{cls.group(1)}"'))
    if eid:
        tries.append(("id", f'id="{eid.group(1)}"'))
    for how, needle in tries:
        hits = _search(src, needle)
        if len(hits) == 1:
            return hits[0], f"found by {how}"
        if len(hits) > 1:
            return None, f"{len(hits)} matches by {how}: ambiguous"
    return None, "no match by text, class or id"


def _css_for_contrast(src: Path, element_html: str, fg: str | None) -> tuple[str, int] | None:
    """The CSS declaration `color: <fg>` in a rule whose selector names one of the element's classes."""
    cm = re.search(r'class="([^"]+)"', element_html)
    classes = cm.group(1).split() if cm else []
    want = css_hex(fg or "")
    for f in sorted(src.rglob("*.css")):
        text = f.read_text(encoding="utf-8")
        for m in re.finditer(r"([^{}]+)\{([^}]*)\}", text):
            if not any(re.search(rf"\.{re.escape(c)}\b", m.group(1)) for c in classes):
                continue
            for d in re.finditer(r"(?<![-\w])color\s*:\s*([^;]+);", m.group(2)):
                if css_hex(d.group(1)) == want:
                    line = text[: m.start(2) + d.start()].count("\n") + 1
                    return _rel(f), line
    return None


def _css_decl(src: Path, classes: list[str], prop: str) -> tuple[str, int] | None:
    """The CSS declaration `<prop>: …` in a rule whose selector names one of the element's classes."""
    for f in sorted(src.rglob("*.css")):
        text = f.read_text(encoding="utf-8")
        for m in re.finditer(r"([^{}]+)\{([^}]*)\}", text):
            if not any(re.search(rf"\.{re.escape(c)}\b", m.group(1)) for c in classes):
                continue
            d = re.search(rf"(?<![-\w]){re.escape(prop)}\s*:", m.group(2))
            if d:
                return _rel(f), text[: m.start(2) + d.start()].count("\n") + 1
    return None


CSS_READING = {"text-justified", "line-height-tight", "text-small"}   # fixed in the CSS rule, if the class has one


def locate(scan: dict[str, Any], config: dict[str, Any]) -> list[Finding]:
    src = _src_dir(config)
    found: dict[str, Finding] = {}

    def add(f: Finding, page: str) -> None:
        if f.id in found:
            if page not in found[f.id].pages:
                found[f.id].pages.append(page)
        else:
            f.pages = [page]
            found[f.id] = f

    for p in scan["pages"]:
        for v in p["axe"]["violations"]:
            for n in v["nodes"]:
                loc = _from_data_src(n["data_src"], src)
                how = "data-src"
                if loc is None:
                    loc, how = _fallback(n["html"], src)
                data: dict[str, Any] = {"locate": how}
                if v["rule"] == "color-contrast" and loc:
                    c = n.get("contrast") or {}
                    data["contrast"] = c
                    data["element_src"] = f"{loc[0]}:{loc[1]}"
                    css = _css_for_contrast(src, n["html"], c.get("fgColor"))
                    loc, data["locate"] = (css, "css rule for element class") if css else (None, "no CSS rule sets this color")
                f = Finding(id=_fid_at(v["rule"], loc, "" if loc else (n["target"] or n["html"])), rule=v["rule"], source="axe",
                            impact=v["impact"], wcag=v["wcag"], help=v["help"], element_html=n["html"],
                            data_src=n["data_src"], file=loc[0] if loc else None, line=loc[1] if loc else None,
                            status="located" if loc else "needs_human", reason=None if loc else data["locate"], data=data)
                add(f, p["id"])
        for i in p["lang_issues"]:
            loc = _from_data_src(i["data_src"], src)
            add(Finding(id=_fid_at(i["rule"], loc), rule=i["rule"], source="lang", impact=i["impact"],
                        wcag=i["wcag"], help=i["message"], data_src=i["data_src"],
                        file=loc[0] if loc else None, line=loc[1] if loc else None,
                        status="located" if loc else "needs_human", reason=None if loc else "no data-src on <main>",
                        data={"content_lang": p["lang"]["content_lang"], "locate": "data-src"}), p["id"])
        for u in p["unreachable_clickables"]:
            loc = _from_data_src(u["data_src"], src)
            add(Finding(id=_fid_at("clickable-not-focusable", loc), rule="clickable-not-focusable",
                        source="keyboard", impact="critical", wcag=["2.1.1", "4.1.2"],
                        help=f"« {u['text']} » looks clickable but the keyboard can never reach it.",
                        data_src=u["data_src"], file=loc[0] if loc else None, line=loc[1] if loc else None,
                        status="located" if loc else "needs_human", reason=None if loc else "no data-src",
                        data={"text": u["text"], "locate": "data-src"}), p["id"])
    for p in scan["pages"]:
        for r in p.get("reading_issues", []):
            css = _css_decl(src, r["classes"], r["prop"]) if r["rule"] in CSS_READING and r.get("prop") else None
            loc = css or _from_data_src(r["data_src"], src)
            how = "css rule for element class" if css else "data-src"
            add(Finding(id=_fid_at(r["rule"], loc, "" if loc else p["id"]), rule=r["rule"], source="reading", impact=r["impact"],
                        wcag=r["wcag"], help=r["message"], data_src=r["data_src"],
                        file=loc[0] if loc else None, line=loc[1] if loc else None,
                        status="located" if loc else "needs_human", reason=None if loc else "page-level: no single line to change",
                        data={"prop": r["prop"], "value": r["value"], "text": r["text"], "locate": how,
                              "personas": ["attention"]}), p["id"])
    # Persona walks: evidence of WHO was blocked. Same element as an existing finding → attach; else new finding.
    related = {"name-missing": {"label", "select-name", "button-name"}, "clickable-not-focusable": {"clickable-not-focusable"}}
    for w in scan.get("walks", []):
        for wf in w["findings"]:
            loc = _from_data_src(wf["data_src"], src)
            twin = next((f for f in found.values() if loc and (f.file, f.line) == loc and
                         (f.rule in related.get(wf["rule"], set()) or f.rule == wf["rule"])), None)
            if twin:
                twin.data.setdefault("personas", [])
                if w["persona"] not in twin.data["personas"]:
                    twin.data["personas"].append(w["persona"])
                if w["page"] not in twin.pages:
                    twin.pages.append(w["page"])
                continue
            f = Finding(id=_fid_at(wf["rule"], loc, "" if loc else w["page"]), rule=wf["rule"], source="walker",
                        impact=wf["impact"], wcag=wf["wcag"], help=wf["message"], data_src=wf["data_src"],
                        file=loc[0] if loc else None, line=loc[1] if loc else None,
                        status="located" if loc else "needs_human", reason=None if loc else "no data-src for this element",
                        data={"personas": [w["persona"]], "locate": "data-src (walker)"})
            add(f, w["page"])
            if w["persona"] not in found[f.id].data["personas"]:
                found[f.id].data["personas"].append(w["persona"])
    for af in scan.get("audit", {}).get("findings", []):
        loc = _from_data_src(af.get("data_src"), src)
        add(Finding(id=_fid_at(af["rule"], loc, "" if loc else af["message"][:40]), rule=af["rule"], source="auditor",
                    impact=af["impact"], wcag=af["wcag"], help=af["message"], data_src=af.get("data_src"),
                    file=loc[0] if loc else None, line=loc[1] if loc else None,
                    status="located" if loc else "needs_human", reason=None if loc else "auditor gave no data-src",
                    data={"locate": "data-src (auditor)"}), af["page"])
    out = list(found.values())
    for f in out:
        log("located" if f.status == "located" else "needs_human", finding=f.id, file=f.file, line=f.line, how=f.data.get("locate"))
    return out


def main() -> None:
    config = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))
    scan = json.loads((REPORTS / "scan.json").read_text(encoding="utf-8"))
    fs = locate(scan, config)
    (REPORTS / "findings.json").write_text(json.dumps([f.model_dump() for f in fs], ensure_ascii=False, indent=2), encoding="utf-8")
    for f in fs:
        print(f"{f.status:<12} {f.rule:<24} {f.file}:{f.line}  pages={','.join(f.pages)}  ({f.data.get('locate')})")


if __name__ == "__main__":
    main()
