"""VERIFY: a separate agent that does not trust the fixers.

In a git worktree it applies the candidate diffs (git apply --check first), builds the app
(blocking), serves it on :4174, rescans it, re-runs the Tab walk and checks the layout
(bounding boxes of every element: block if one moved more than 4 px). An LLM critic then
reviews each diff. A fix is KEPT only if: its violation is gone, no new violation appeared,
the build is OK, the layout is OK and the critic is OK. Every drop carries its exact error,
which memory.py hands back to the fixer for one retry.
"""
from __future__ import annotations

import asyncio
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from playwright.async_api import async_playwright
from pydantic import BaseModel, Field

from . import HOME, REPORTS, ROOT, WINDOWS, app_env, llm, tool
from .browser import launch
from .fixer import apply_edits, unified
from .harness import BudgetExceeded, Log, budget
from .memory import RunState
from .models import Edit, FileFix, Finding
from .perceiver import perceive
from .walker import walk_all

log = Log("verifier")
WT = HOME / ".a11y-tmp" / "worktree"   # outside the checked repo, so it never shows up in its git status
LAYOUT_TOLERANCE_PX = 4
RENAMED_SIZE_TOLERANCE_PX = 12

# Elements are keyed by data-src; an app built without it is keyed by DOM position (child indices), which a
# div → button rename keeps and an added/removed element changes.
JS_BOXES = """() => { document.getAnimations().forEach(a => { try { a.cancel(); } catch (e) {} });   // looping motion would move boxes between two measures
  const tagged = document.querySelectorAll('[data-src]');
  const els = tagged.length ? Array.from(tagged)
    : Array.from(document.body.querySelectorAll('*')).filter(el => !['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(el.tagName));
  const path = el => { const p = []; for (let e = el; e && e !== document.body; e = e.parentElement)
    p.unshift(Array.prototype.indexOf.call(e.parentElement.children, e)); return 'path:' + p.join('/'); };
  return els.filter(el => { const s = getComputedStyle(el); return s.display !== 'none' && s.visibility !== 'hidden'; })
    .map(el => { const r = el.getBoundingClientRect();
      return { src: tagged.length ? el.getAttribute('data-src') : path(el), tag: el.tagName.toLowerCase(),
               box: [r.x, r.y, r.width, r.height].map(Math.round) }; }); }"""


class CriticVerdict(BaseModel):
    approve: bool
    risk: str = Field(pattern="^(low|medium|high)$")
    concerns: list[str] = Field(default_factory=list, max_length=5)


CRITIC_SYSTEM = """You review ONE accessibility fix (a unified diff) in a React + TypeScript app.
You did not write it. Approve only if it truly fixes the stated finding for disabled users, keeps
visible behaviour identical, and its text (alt, labels) is accurate, specific and in the page language.
Reject vague alt text ("image", file names), ARIA where native HTML would do, or anything that could
mislead a screen reader user."""


def critic_keeps(status: str, backend: str) -> bool:
    """A rule fix may stand on the measured checks alone; text the AI wrote (alt, names) needs the critic's approval."""
    return status == "ok" or (status in ("not_run", "unavailable") and backend == "rules")


@dataclass
class Unit:
    """The smallest thing the verifier keeps or drops: the edits for one finding (plus findings they also fix)."""
    file: str
    finding_ids: list[str]
    edits: list[Edit]
    diff: str
    backend: str
    checks: dict[str, Any] = field(default_factory=dict)
    status: str = "candidate"
    error: str | None = None


def units_from(fixes: list[FileFix]) -> list[Unit]:
    out = []
    for ff in fixes:
        if not ff.edits:
            continue
        before = (ROOT / ff.file).read_text(encoding="utf-8")
        groups: dict[str, list[Edit]] = {}
        for e in ff.edits:
            groups.setdefault(e.finding_id, []).append(e)
        for fid, edits in groups.items():
            after, _ = apply_edits(before, edits)
            ids = [fid] + ff.also.get(fid, [])  # findings fixed by the same edit travel with it
            out.append(Unit(ff.file, ids, edits, unified(ff.file, before, after), "llm" if fid in ff.by_llm else "rules"))
    return out


def _port_open(port: int) -> bool:
    # vite binds "localhost", which is ::1 on some hosts (GitHub runners) and 127.0.0.1 on others
    for host, fam in (("127.0.0.1", socket.AF_INET), ("::1", socket.AF_INET6)):
        try:
            with socket.socket(fam) as s:
                s.settimeout(0.5)
                if s.connect_ex((host, port)) == 0:
                    return True
        except OSError:
            pass
    return False


def eol(path: Path) -> str:
    """The file's own line ending: patches and rewrites must keep it (a CRLF patch never applies to an LF file)."""
    return "\r\n" if path.exists() and b"\r\n" in path.read_bytes() else "\n"


def command(app_dir: Path, line: str) -> list[str]:
    """A config command line → argv; the program is taken from the app's node_modules/.bin first (vite, next, ng, http-server…)."""
    argv = shlex.split(line, posix=not WINDOWS)
    local = app_dir / "node_modules" / ".bin" / (argv[0] + (".cmd" if WINDOWS else ""))
    return [str(local) if local.exists() else tool(argv[0]), *argv[1:]]


def build_command(app_dir: Path, config: dict[str, Any]) -> list[str] | None:
    """`build` in a11y.config.json (default "npm run build"); null or "" for a site with nothing to build (plain HTML)."""
    line = config.get("build", "npm run build")
    return command(app_dir, line) if line else None


def serve_command(app_dir: Path, port: int, config: dict[str, Any]) -> list[str]:
    """`static_dir`: serve that folder (plain HTML, Angular/React builds); `serve`: any command with {port} (e.g. next start);
    neither: vite preview (the demo app)."""
    if config.get("static_dir") is not None:
        return [sys.executable, "-m", "a11y_agent.static_server", str(app_dir / config["static_dir"]), str(port)]
    return command(app_dir, (config.get("serve") or "vite preview --port {port} --strictPort").replace("{port}", str(port)))


class Server:
    """The app's preview server in its own process group, so stopping it really frees the port."""

    def __init__(self, app_dir: Path, port: int, config: dict[str, Any] | None = None) -> None:
        self.port = port
        if _port_open(port):
            raise RuntimeError(f"port {port} already in use")
        argv = serve_command(app_dir, port, config or {})
        group: dict[str, Any] = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}  # type: ignore[attr-defined]  # Windows-only
        REPORTS.mkdir(exist_ok=True)
        self.log = open(REPORTS / f"preview-{port}.log", "ab")   # why a preview died, if it does
        self.p = subprocess.Popen(argv, cwd=app_dir,
                                  stdout=self.log, stderr=subprocess.STDOUT, env=app_env(), **group)
        for _ in range(600):   # next start / ng serve can take a while
            if _port_open(port):
                return
            if self.p.poll() is not None:
                break
            time.sleep(0.1)
        self.terminate()
        raise RuntimeError(f"preview did not start on :{port} ({' '.join(argv)})")

    def terminate(self) -> None:
        if WINDOWS:   # vite.cmd → cmd.exe → node: kill the whole tree or node keeps the port
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.p.pid)], capture_output=True)
        else:
            try:
                os.killpg(self.p.pid, signal.SIGTERM)  # type: ignore[attr-defined,unused-ignore]
            except ProcessLookupError:
                pass
        self.p.wait(timeout=10)
        self.log.close()
        for _ in range(50):
            if not _port_open(self.port):
                return
            time.sleep(0.1)


class Sandbox:
    """A git worktree mirroring the current working tree of the app; reset before each evaluation."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.c = config
        self.app = WT / config["app_dir"]

    def _links(self) -> list[tuple[Path, Path]]:
        return [(nm, WT / nm.relative_to(ROOT)) for nm in (ROOT / "node_modules", ROOT / self.c["app_dir"] / "node_modules")]

    def _unlink(self) -> None:
        """Remove the node_modules links first, so deleting the worktree can never delete the real node_modules."""
        for _, link in self._links():
            if link.is_symlink():
                link.unlink()
            elif WINDOWS and link.exists():
                os.rmdir(link)   # a junction: removes the link itself, never its target

    def create(self) -> None:
        if WT.exists():
            self._unlink()
            subprocess.run(["git", "worktree", "remove", "--force", str(WT)], cwd=ROOT, capture_output=True)
            shutil.rmtree(WT, ignore_errors=True)
        subprocess.run(["git", "worktree", "prune"], cwd=ROOT, capture_output=True)
        r = subprocess.run(["git", "worktree", "add", "--detach", str(WT), "HEAD"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            raise RuntimeError(f"git worktree add failed: {r.stderr}")
        for nm, link in self._links():
            if nm.exists() and not link.exists():
                if WINDOWS:   # symlinks need admin / developer mode on Windows; junctions do not
                    import _winapi
                    _winapi.CreateJunction(str(nm), str(link))  # type: ignore[attr-defined]  # Windows-only
                else:
                    link.symlink_to(nm, target_is_directory=True)

    def reset(self) -> None:
        """Mirror the working tree's app sources (not node_modules/dist) into the worktree."""
        src = ROOT / self.c["app_dir"]
        for item in src.iterdir():
            if item.name in ("node_modules", "dist", ".next", ".angular", "out"):
                continue
            dst = self.app / item.name
            if dst.is_dir() and not dst.is_symlink():
                shutil.rmtree(dst)
            elif dst.exists():
                dst.unlink()
            (shutil.copytree if item.is_dir() else shutil.copy2)(item, dst)

    def apply_all(self, units: list[Unit]) -> str | None:
        """git apply --check each unit on the clean tree, then compose all edits per file (no hunk conflicts)."""
        for u in units:
            err = self.apply(u, check_only=True)
            if err:
                return f"{u.file}: {err}"
        by_file: dict[str, list[Edit]] = {}
        for u in units:
            by_file.setdefault(u.file, []).extend(u.edits)
        for file, edits in by_file.items():
            path = WT / file
            new, errs = apply_edits(path.read_text(encoding="utf-8"), edits)
            if errs:
                return f"{file}: edits conflict: {'; '.join(errs)}"
            path.write_text(new, encoding="utf-8", newline=eol(path))
        return None

    def apply(self, unit: Unit, check_only: bool = False) -> str | None:
        with tempfile.NamedTemporaryFile("w", suffix=".patch", delete=False, encoding="utf-8", newline=eol(WT / unit.file)) as f:
            f.write(unit.diff)
        try:
            chk = subprocess.run(["git", "apply", "--check", "--recount", f.name], cwd=WT, capture_output=True, text=True, encoding="utf-8")
            if chk.returncode != 0:
                return "git apply --check failed: " + chk.stderr.strip()[-600:]
            if check_only:
                return None
            subprocess.run(["git", "apply", "--recount", f.name], cwd=WT, check=True, capture_output=True)
            return None
        finally:
            os.unlink(f.name)

    def build(self) -> str | None:
        env = app_env(A11Y_DATA_SRC="1")
        argv = build_command(self.app, self.c)
        if argv is None:
            return None
        r = subprocess.run(argv, cwd=self.app, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return None if r.returncode == 0 else "build failed: " + (r.stdout + r.stderr).strip()[-1500:]

    def serve(self, port: int) -> "Server":
        return Server(self.app, port, self.c)

    def patch(self) -> str:
        # bytes, not text mode: keep each file's own line endings in the patch
        return subprocess.run(["git", "diff", "--", self.c["app_dir"]], cwd=WT, capture_output=True).stdout.decode("utf-8")

    def remove(self) -> None:
        self._unlink()
        subprocess.run(["git", "worktree", "remove", "--force", str(WT)], cwd=ROOT, capture_output=True)


async def layout_boxes(base_url: str, pages: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    async with async_playwright() as pw:
        b = await launch(pw)
        try:
            ctx = await b.new_context(viewport={"width": 1100, "height": 900})
            out = {}
            for p in pages:
                page = await ctx.new_page()
                await page.goto(base_url.rstrip("/") + p["path"], wait_until="networkidle")
                out[p["id"]] = await page.evaluate(JS_BOXES)
                await page.close()
            return out
        finally:
            await b.close()


def layout_problems(before: dict[str, list], after: dict[str, list], vertical_reflow_ok: bool = False) -> list[str]:
    """Match elements by source location (data-src + occurrence), not by list position; report each mismatch on its own.
    vertical_reflow_ok: a line-spacing fix makes text taller, so what is below it moves DOWN; that is the fix working.
    Then only a horizontal move, a width change or a shrink counts."""
    def keyed(boxes: list[dict[str, Any]]) -> dict[tuple[str, int], dict[str, Any]]:
        seen: Counter = Counter()
        out = {}
        for x in boxes:
            out[(x["src"], seen[x["src"]])] = x
            seen[x["src"]] += 1
        return out
    problems = []
    for pid, a in before.items():
        ka, kb = keyed(a), keyed(after.get(pid, []))
        problems += [f"{pid}: <{ka[k]['tag']}> {k[0]} disappeared" for k in ka.keys() - kb.keys()]
        problems += [f"{pid}: <{kb[k]['tag']}> {k[0]} appeared" for k in kb.keys() - ka.keys()]
        for k in ka.keys() & kb.keys():
            x, y = ka[k], kb[k]
            pos = max(abs(i - j) for i, j in zip(x["box"][:2], y["box"][:2]))
            size = max(abs(i - j) for i, j in zip(x["box"][2:], y["box"][2:]))
            # a <div> renamed to <button> picks up the browser's button padding/border: allow it on that element only
            size_tol = RENAMED_SIZE_TOLERANCE_PX if x["tag"] != y["tag"] else LAYOUT_TOLERANCE_PX
            if vertical_reflow_ok:
                dx, dw = abs(x["box"][0] - y["box"][0]), abs(x["box"][2] - y["box"][2])
                down_or_taller = y["box"][1] >= x["box"][1] - LAYOUT_TOLERANCE_PX and y["box"][3] >= x["box"][3] - LAYOUT_TOLERANCE_PX
                if dx <= LAYOUT_TOLERANCE_PX and dw <= size_tol and down_or_taller:
                    continue
            if pos > LAYOUT_TOLERANCE_PX or size > size_tol:
                problems.append(f"{pid}: <{y['tag']}> {y['src']} moved/resized by {max(pos, size)}px {x['box']} → {y['box']}")
    return problems


def _src_file(config: dict[str, Any], data_src: str | None) -> str | None:
    return f"{config['app_dir']}/{data_src.rpartition(':')[0]}" if data_src else None


def signatures(scan: dict[str, Any], config: dict[str, Any]) -> Counter:
    """What is wrong, per (rule, file or page): used to spot NEW violations."""
    c: Counter = Counter()
    for p in scan["pages"]:
        for v in p["axe"]["violations"]:
            for n in v["nodes"]:
                c[(v["rule"], _src_file(config, n["data_src"]) or p["id"])] += 1
        for i in p["lang_issues"]:
            c[(i["rule"], p["id"])] += 1
        for u in p["unreachable_clickables"]:
            c[("clickable-not-focusable", _src_file(config, u["data_src"]) or p["id"])] += 1
    return c


def _same_el(a: str | None, b: str | None) -> bool:
    """Same element without data-src: same markup, or same visible text (a fix may change the tag, e.g. span -> label)."""
    if not a or not b:
        return False
    text = lambda h: " ".join(re.sub(r"<[^>]+>", " ", h).split())
    return a == b or (bool(text(a)) and text(a) == text(b))


def still_there(f: Finding, scan: dict[str, Any], config: dict[str, Any]) -> bool:
    """Is this finding's violation still present after the fix? (same rule, same source line ±2 / same page)."""
    target = f.data.get("element_src") or f.data_src
    tfile, _, tline = (target or "").rpartition(":")
    def near(ds: str | None) -> bool:
        if ds and target and ds == target:   # same pseudo-location (e.g. "html:<p>…" for plain HTML)
            return True
        if not ds or not tline.isdigit():
            return False
        file, _, line = ds.rpartition(":")
        return file == tfile and line.isdigit() and abs(int(line) - int(tline)) <= 2
    if f.source == "walker":
        return any(wf["rule"] == f.rule and (near(wf["data_src"]) or ((not tline or not wf.get("data_src")) and wf["page"] in f.pages))
                   for w in scan.get("walks", []) for wf in w["findings"])
    for p in scan["pages"]:
        if p["id"] not in f.pages:
            continue
        if f.source == "lang":
            if any(i["rule"] == f.rule for i in p["lang_issues"]):
                return True
        elif f.source == "reading":
            if any(r["rule"] == f.rule and (near(r["data_src"]) or not tline or not r.get("data_src")) for r in p.get("reading_issues", [])):
                return True
        elif f.rule == "clickable-not-focusable":
            if any(near(u["data_src"]) for u in p["unreachable_clickables"]):
                return True
        elif any(v["rule"] == f.rule and any(near(n["data_src"]) or (not n.get("data_src") and _same_el(n.get("html"), f.element_html))
                                             for n in v["nodes"]) for v in p["axe"]["violations"]):
            return True   # no data-src (plain HTML): same rule on the same element markup = still there
    return False


@dataclass
class Eval:
    ok: bool
    stage: str
    error: str | None = None
    scan: dict[str, Any] | None = None
    new: list[str] = field(default_factory=list)
    layout: list[str] = field(default_factory=list)


class Verifier:
    def __init__(self, config: dict[str, Any], findings: list[Finding], baseline: dict[str, Any], port: int = 4174) -> None:
        self.c = config
        self.findings = {f.id: f for f in findings}
        self.baseline = baseline
        self.port = port
        self.sb = Sandbox(config)
        self.base_boxes: dict[str, list] | None = None
        self.evals = 0

    async def evaluate(self, units: list[Unit], tag: str) -> Eval:
        self.evals += 1
        self.sb.reset()
        err = self.sb.apply_all(units)
        if err:
            return Eval(False, "apply", err)
        err = self.sb.build()
        if err:
            return Eval(False, "build", err)
        try:
            server = self.sb.serve(self.port)
        except RuntimeError as ex:
            return Eval(False, "serve", str(ex)[:300])
        # static_server binds 127.0.0.1; on Windows "localhost" can resolve to ::1 first
        host = "127.0.0.1" if self.c.get("static_dir") is not None else "localhost"
        try:
            url = f"http://{host}:{self.port}"
            scan = await perceive(self.c, url, prefix=f"{tag}-")
            scan["walks"] = await walk_all(self.c, url)   # re-walk: the personas try the task again
            boxes = await layout_boxes(url, self.c["pages"])
        except Exception as ex:   # the preview died or refused: these fixes are not verified, so they are dropped
            alive = server.p.poll() is None
            return Eval(False, "serve", f"{type(ex).__name__}: {str(ex).splitlines()[0][:200]}"
                        f" (preview {'running' if alive else 'stopped'}; see reports/preview-{self.port}.log)")
        finally:
            server.terminate()
        before, after = signatures(self.baseline, self.c), signatures(scan, self.c)
        new = [f"{rule} on {where}: {before[(rule, where)]} → {n}" for (rule, where), n in after.items() if n > before[(rule, where)]]
        reflow = any(self.findings[i].rule == "line-height-tight" for u in units for i in u.finding_ids if i in self.findings)
        lay = layout_problems(self.base_boxes or {}, boxes, vertical_reflow_ok=reflow)
        ok = not new and not lay
        return Eval(ok, "rescan" if new else ("layout" if lay else "ok"),
                    "; ".join(new + lay) or None, scan, new, lay)

    @staticmethod
    def _mark(units: list[Unit], e: Eval) -> None:
        for u in units:
            u.checks.update(apply="ok" if e.stage != "apply" else "failed",
                            build="ok" if e.stage not in ("apply", "build") else ("failed" if e.stage == "build" else "-"),
                            no_new_violation="failed" if e.new else "ok", layout="failed" if e.layout else "ok")
            if not e.ok:
                u.status, u.error = "dropped", f"{e.stage}: {e.error}"

    async def isolate(self, units: list[Unit], failed: Eval) -> list[Unit]:
        """`units` fail together: find who breaks what by halving (≈ 2·log2(n) builds for one bad fix, not n)."""
        if len(units) == 1:
            self._mark(units, failed)
            return []
        mid = len(units) // 2
        passing: list[Unit] = []
        for half in (units[:mid], units[mid:]):
            e = await self.evaluate(half, "verify-part")
            if e.ok:
                self._mark(half, e)
                passing += half
            else:
                passing += await self.isolate(half, e)
        if len(passing) < len(units):
            return passing
        # both halves pass alone but not together: add the second half one fix at a time
        keep = list(units[:mid])
        for u in units[mid:]:
            e = await self.evaluate(keep + [u], "verify-pair")
            if e.ok:
                keep.append(u)
            else:
                self._mark([u], e)
                u.error = f"conflicts with other fixes when combined — {e.stage}: {e.error}"
        return keep

    async def critic(self, u: Unit) -> dict[str, Any]:
        if not llm.enabled():
            return {"status": "not_run", "reason": "no LLM key"}
        fs = [self.findings[i] for i in u.finding_ids if i in self.findings]
        langs = {p["id"]: p["lang"]["content_lang"] for p in self.baseline.get("pages", [])}
        text = "\n".join(f"Finding {f.id}: {f.rule} (WCAG {', '.join(f.wcag)}) {f.help} · shown on page(s) "
                         + ", ".join(f"{pg} (content language: {langs.get(pg, '?')})" for pg in f.pages) for f in fs)
        try:
            v = await llm.ask_json(CriticVerdict, CRITIC_SYSTEM,
                                   [{"type": "text", "text": f"{text}\n\nDiff:\n{u.diff}"}], budget("critic", self.c.get("budgets")), log,
                                   role="critic")
            return {"status": "ok" if v.approve else "rejected", **v.model_dump()}
        except (llm.LLMFailed, BudgetExceeded) as e:
            # API down / rate-limited is not a verdict: the measured checks stand, the report says the critic was unavailable.
            down = str(e).startswith(("gemini:", "groq:", "anthropic:", "replay:")) or isinstance(e, BudgetExceeded)
            return {"status": "unavailable" if down else "failed", "reason": str(e)}
        except Exception as e:   # SDK network / rate-limit errors
            return {"status": "unavailable", "reason": f"{type(e).__name__}: {str(e)[:200]}"}

    async def run(self, units: list[Unit], state: RunState) -> dict[str, Any]:
        t0 = time.time()
        self.sb.create()
        try:
            self.base_boxes = await layout_boxes(self.c["base_url"], self.c["pages"])
            # 1. Each unit on its own: apply, build, rescan, layout. Isolates who breaks what.
            together = await self.evaluate(units, "verify-all") if units else Eval(True, "ok", scan=self.baseline)
            if together.ok:
                passing = list(units)
                for u in units:
                    u.checks.update(apply="ok", build="ok", no_new_violation="ok", layout="ok")
            else:
                log("all_together_failed", stage=together.stage, error=together.error)
                passing = await self.isolate(units, together)
            # 2. Critic reviews every diff that survived, in parallel.
            verdicts = await asyncio.gather(*(self.critic(u) for u in passing))
            kept = []
            for u, v in zip(passing, verdicts):
                u.checks["critic"] = v
                if critic_keeps(v["status"], u.backend):
                    kept.append(u)
                elif v["status"] in ("not_run", "unavailable"):
                    u.status, u.error = "dropped", f"texte écrit par l'IA non relu : critique IA {v['status']} ({v.get('reason', '')[:120]})"
                else:
                    u.status, u.error = "dropped", f"critic: {'; '.join(v.get('concerns') or [v.get('reason', '')])}"
            # 3. Final build with everything kept; every kept fix must make its own violation disappear.
            final = await self.evaluate(kept, "after") if kept else Eval(True, "ok", scan=self.baseline)
            if not final.ok:   # interaction between fixes: refuse all rather than ship something unverified
                for u in kept:
                    u.status, u.error = "dropped", f"combined run failed at {final.stage}: {final.error}"
                kept, final = [], Eval(True, "ok", scan=self.baseline)
            for u in list(kept):
                gone = {fid: not still_there(self.findings[fid], final.scan or {}, self.c) for fid in u.finding_ids if fid in self.findings}
                u.checks["violation_gone"] = gone
                if not all(gone.values()):
                    u.status, u.error = "dropped", "violation still present after the fix: " + ", ".join(k for k, g in gone.items() if not g)
                    kept.remove(u)
            if any(u.status == "dropped" and "violation still present" in (u.error or "") for u in units):
                final = await self.evaluate(kept, "after") if kept else Eval(True, "ok", scan=self.baseline)
            for u in kept:
                u.status = "kept"
            patch = ""
            if kept:
                self.sb.reset()
                self.sb.apply_all(kept)
                patch = self.sb.patch()
            for u in units:
                for fid in u.finding_ids:
                    if u.status == "kept":
                        state.set_status(fid, "fixed")
                    else:
                        state.fail_last(fid, u.error or "dropped")
            in_units = {i for u in units for i in u.finding_ids}
            resolved_elsewhere = [fid for fid, f in self.findings.items() if fid not in in_units and f.status == "located"
                                  and kept and not still_there(f, final.scan or {}, self.c)]
            res = {"duration_s": round(time.time() - t0, 1), "evaluations": self.evals,
                   "resolved_by_other_fix": resolved_elsewhere,
                   "units": [{"file": u.file, "finding_ids": u.finding_ids, "backend": u.backend, "status": u.status,
                              "error": u.error, "checks": u.checks, "diff": u.diff} for u in units],
                   "after_scan": final.scan, "patch": patch}
            log("verified", kept=sum(u.status == "kept" for u in units), dropped=sum(u.status == "dropped" for u in units),
                evaluations=self.evals, seconds=res["duration_s"])
            return res
        finally:
            self.sb.remove()
