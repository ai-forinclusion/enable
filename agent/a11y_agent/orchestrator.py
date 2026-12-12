"""Orchestrator: a plain state machine. No LLM decides what happens next.

BUILD → PERCEIVE → WALK → AUDIT → LOCATE → FIX → VERIFY → (RETRY → FIX | REPORT)

WALK/AUDIT arrive in M4 and are explicit "not implemented yet" states, so the log never pretends they ran.
RETRY sends the findings the verifier dropped back to their fixer once (previous diff + exact error).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
from enum import Enum
from pathlib import Path
from typing import Any

from . import REPORTS, ROOT, app_env, license, llm, stats
from .auditor import audit_pages
from .fixer import fix_all
from .harness import Log
from .locator import locate
from .memory import RunState
from .narrator import narrate
from .perceiver import perceive, summary
from .reporter import pr_body, voice_preview
from .simplifier import simplify
from .statement import statement
from .triage import triage
from .verifier import Server, Verifier, _port_open, build_command, units_from
from .walker import summary as walk_summary
from .walker import walk_all

log = Log("orchestrator")


class S(str, Enum):
    BUILD = "BUILD"; PERCEIVE = "PERCEIVE"; WALK = "WALK"; AUDIT = "AUDIT"; LOCATE = "LOCATE"
    FIX = "FIX"; VERIFY = "VERIFY"; RETRY = "RETRY"; REPORT = "REPORT"; DONE = "DONE"; FAILED = "FAILED"


class Run:
    def __init__(self, config: dict[str, Any], stop_after: S = S.REPORT, skip_build: bool = False) -> None:
        self.c = config
        self.stop_after = stop_after
        self.skip_build = skip_build
        self.ctx: dict[str, Any] = {"timings": {}}
        self.preview: Server | None = None
        self.ent = license.current()
        log("license", plan=self.ent.plan, org=self.ent.org, repo=self.ent.repo, reason=self.ent.reason)
        print(f"license: {self.ent.note_fr()}")
        cap = self.ent.features.get("max_pages")
        if cap and len(config["pages"]) > cap:
            self.c = {**config, "pages": config["pages"][:cap]}
            print(f"  plan {self.ent.plan}: {cap} page(s) testée(s) sur {len(config['pages'])}")

    # -- states ---------------------------------------------------------------------
    def build(self) -> S:
        if not self.skip_build:
            env = app_env(A11Y_DATA_SRC="1")
            argv = build_command(ROOT / self.c["app_dir"], self.c) or [sys.executable, "-c", ""]   # nothing to build: plain HTML
            r = subprocess.run(argv, cwd=ROOT / self.c["app_dir"], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                self.ctx["error"] = "build failed:\n" + (r.stdout + r.stderr)[-2000:]
                return S.FAILED
        port = int(self.c["base_url"].rsplit(":", 1)[1].split("/")[0])
        if not _port_open(port):
            try:
                self.preview = Server(ROOT / self.c["app_dir"], port, self.c)
            except RuntimeError as e:
                self.ctx["error"] = str(e)
                return S.FAILED
        return S.PERCEIVE

    def perceive(self) -> S:
        scan = asyncio.run(perceive(self.c))
        self.ctx["scan"] = scan
        print(summary(scan))
        return S.WALK

    def walk(self) -> S:
        walks = asyncio.run(walk_all(self.c))
        self.ctx["scan"]["walks"] = walks
        (REPORTS / "walks.json").write_text(json.dumps(walks, ensure_ascii=False, indent=2), encoding="utf-8")
        print(walk_summary(walks))
        return S.AUDIT

    def audit(self) -> S:
        # Advice only (never a code change): hard-to-read passages for the attention persona.
        simp = asyncio.run(simplify(self.ctx["scan"], use_llm=self.ent.allows("auditor")))
        self.ctx["scan"]["simplify"] = simp
        print(f"simplifier: {len(simp['suggestions'])} suggestion(s), "
              f"{sum(x['status'] == 'proposed' for x in simp['suggestions'])} with a proposed wording")
        if not self.ent.allows("auditor"):
            res = {"status": "not_run", "reason": "plan gratuit", "findings": []}
            self.ctx["scan"]["audit"] = res
            print("auditor: not_run (plan gratuit)")
            return S.LOCATE
        res = asyncio.run(audit_pages(self.ctx["scan"], self.c))
        self.ctx["scan"]["audit"] = res
        print(f"auditor: {res['status']}" + (f" · {len(res['findings'])} finding(s)" if res["status"] == "ok" else f" ({res.get('reason')})"))
        return S.LOCATE

    def locate(self) -> S:
        (REPORTS / "scan.json").write_text(json.dumps(self.ctx["scan"], ensure_ascii=False, indent=2), encoding="utf-8")
        fs = locate(self.ctx["scan"], self.c)
        self.ctx["findings"] = fs
        self.ctx["scan"]["triage"] = asyncio.run(triage(fs, self.ctx["scan"].get("walks", []), use_llm=self.ent.allows("auditor")))
        t = self.ctx["scan"]["triage"]
        print(f"triage ({t['source']}): {t['counts']['bloquant']} bloquant(s), {t['counts']['gênant']} gênant(s), {t['counts']['mineur']} mineur(s)")
        (REPORTS / "findings.json").write_text(json.dumps([f.model_dump() for f in fs], ensure_ascii=False, indent=2), encoding="utf-8")
        if not self.ent.allows("fix"):   # free plan: report the barriers, propose no code
            self.ctx["verification"] = {"units": [], "patch": "", "skipped": {}, "mode": "report_only"}
            (REPORTS / "a11y-fix.patch").write_text("", encoding="utf-8")
            return S.REPORT
        return S.FIX

    def fix(self) -> S:
        todo = self.ctx.get("retry") or self.ctx["findings"]
        fixes = asyncio.run(fix_all(todo, overrides=self.c.get("budgets")))
        if self.ctx.get("retry"):
            redo = {f.id for f in todo}
            # keep earlier per-file fixes for findings not being redone; add the new ones
            old = [ff.model_copy(update={"edits": [e for e in ff.edits if e.finding_id not in redo],
                                         "also": {k: v for k, v in ff.also.items() if k not in redo}})
                   for ff in self.ctx["fixes"]]
            fixes = [f for f in old if f.edits] + fixes
        self.ctx["fixes"] = fixes
        out = REPORTS / "fixes"
        out.mkdir(exist_ok=True)
        for f in fixes:
            if f.diff:
                (out / (f.file.replace("/", "__") + ".diff")).write_text(f.diff, encoding="utf-8")
        (REPORTS / "fix.json").write_text(json.dumps([f.model_dump() for f in fixes], ensure_ascii=False, indent=2), encoding="utf-8")
        return S.VERIFY

    def verify(self) -> S:
        v = Verifier(self.c, self.ctx["findings"], self.ctx["scan"])
        res = asyncio.run(v.run(units_from(self.ctx["fixes"]), RunState()))
        res["skipped"] = {s["finding_id"]: s["reason"] for f in self.ctx["fixes"] for s in f.skipped}
        self.ctx["verification"] = res
        (REPORTS / "verification.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        (REPORTS / "a11y-fix.patch").write_text(res["patch"], encoding="utf-8", newline="")   # keep CRLF/LF as git gave them
        for u in res["units"]:
            print(f"  {'KEPT   ' if u['status'] == 'kept' else 'DROPPED'} {u['file']} {','.join(u['finding_ids'])}"
                  + (f"  ← {u['error'][:140]}" if u["error"] else ""))
        return S.RETRY

    def retry(self) -> S:
        state = RunState()
        fx = {f.id: f for f in self.ctx["findings"]}
        again = []
        for u in self.ctx["verification"]["units"]:
            if u["status"] == "kept":
                continue
            for fid in u["finding_ids"]:
                stop = state.should_stop(fid)
                if stop:
                    state.set_status(fid, "needs_human", stop)
                elif fid in fx:
                    again.append(fx[fid])
        # Pass 2: barriers the personas could only reach once the first fixes let them go further.
        known = {f.id for f in self.ctx["findings"]}
        after = self.ctx["verification"].get("after_scan") or {}
        if after.get("walks") and not self.ctx.get("retried"):
            new = [f for f in locate({"pages": [], "walks": after["walks"]}, self.c) if f.id not in known and f.status == "located"]
            for f in new:
                f.data["discovered"] = "pass 2 (étape atteinte grâce aux premiers correctifs)"
            self.ctx["findings"] += new
            self.ctx["pass2"] = [f.id for f in new]
            again += new
            if new:
                log("pass2_findings", findings=[f.id for f in new])
        if again and not self.ctx.get("retried"):
            self.ctx["retried"] = True
            self.ctx["retry"] = again
            log("retry", findings=[f.id for f in again])
            return S.FIX
        return S.REPORT

    def report(self) -> S:
        after = self.ctx["verification"].get("after_scan") or self.ctx["scan"]
        goals = {p["id"]: (p.get("task") or {}).get("goal") for p in self.c.get("pages", [])}
        has_after = self.ctx["verification"].get("after_scan") is not None
        self.ctx["scan"]["amira"] = asyncio.run(narrate(self.ctx["scan"], after if has_after else None,
                                                        use_llm=self.ent.allows("auditor"), goals=goals))
        log("amira", pages=list(self.ctx["scan"]["amira"]), sources=[v["source"] for v in self.ctx["scan"]["amira"].values()])
        model = llm.label()
        (REPORTS / "voice-preview.html").write_text(voice_preview(self.ctx["scan"], after), encoding="utf-8")
        (REPORTS / "statement.md").unlink(missing_ok=True)   # never leave a stale one from an earlier run
        if self.ent.allows("statement"):
            (REPORTS / "statement.md").write_text(statement(self.ctx["scan"], after, self.ctx["findings"], self.ctx["verification"], model), encoding="utf-8")
        body = pr_body(self.ctx["scan"], self.ctx["verification"], self.ctx["findings"], model=model,
                       pass2=self.ctx.get("pass2", []), license_note=self.ent.note_fr(),
                       statement=self.ent.allows("statement"))
        (REPORTS / "pr-body.md").write_text(body, encoding="utf-8")
        self.send_stats()
        return S.DONE

    def send_stats(self) -> None:
        """Opt-in (A11Y_STATS_URL) and paid plans only: this run's counts to the client's stats page."""
        if not os.environ.get("A11Y_STATS_URL"):
            return
        key, repo = license.load_key(), license.current_repo()
        if self.ent.plan == "free" or not key or not repo:
            log("stats", status="skipped", reason="free plan, or no key / repo")
            return
        data = stats.payload(repo, self.ctx["scan"], self.ctx["verification"], self.ctx["findings"],
                             sum(self.ctx["timings"].values()))
        status = stats.send(data, key)
        log("stats", status=status, **data)
        print(f"stats: {status}")

    # -- loop -----------------------------------------------------------------------
    def run(self) -> S:
        handlers = {S.BUILD: self.build, S.PERCEIVE: self.perceive, S.WALK: self.walk, S.AUDIT: self.audit,
                    S.LOCATE: self.locate, S.FIX: self.fix, S.VERIFY: self.verify, S.RETRY: self.retry, S.REPORT: self.report}
        state = S.BUILD
        try:
            while state not in (S.DONE, S.FAILED):
                t0 = time.time()
                log("enter", state=state.value)
                nxt = handlers[state]()
                self.ctx["timings"][state.value] = round(self.ctx["timings"].get(state.value, 0) + time.time() - t0, 2)
                log("exit", state=state.value, next=nxt.value, seconds=self.ctx["timings"][state.value])
                if state == self.stop_after and nxt != S.FAILED:
                    return S.DONE
                state = nxt
            return state
        finally:
            if self.preview:
                self.preview.terminate()


def rerun_in(repo: Path, rest: list[str]) -> int:
    """ROOT is fixed at import time, so run the agent again with A11Y_REPO pointing at the other project."""
    if not (repo / "a11y.config.json").is_file():
        print(f"{repo}: no a11y.config.json (copy the one from this repo and set app_dir, src_dir, pages)")
        return 2
    if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=repo, capture_output=True).returncode != 0:
        print(f"{repo}: not a git repository (fixes are tested in a git worktree)")
        return 2
    return subprocess.run([sys.executable, "-m", "a11y_agent.orchestrator", *rest], env={**os.environ, "A11Y_REPO": str(repo)}).returncode


def main() -> None:
    ap = argparse.ArgumentParser(description="A11y Agent orchestrator")
    ap.add_argument("--until", default="REPORT", choices=[s.value for s in S])
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--repo", help="folder of the project to check and fix (a git repo with a11y.config.json); default: this repo")
    a = ap.parse_args()
    if a.repo and Path(a.repo).resolve() != ROOT:
        raise SystemExit(rerun_in(Path(a.repo).resolve(), ["--until", a.until] + (["--skip-build"] if a.skip_build else [])))
    REPORTS.mkdir(exist_ok=True)
    for f in ("agent-log.jsonl", "run_state.json"):
        (REPORTS / f).unlink(missing_ok=True)
    config = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))
    run = Run(config, S(a.until), a.skip_build)
    engine = os.environ.get("A11Y_ENGINE", "langgraph")   # same handlers either way; native = the plain while loop
    if engine == "langgraph":
        try:
            import langgraph  # noqa: F401
        except ImportError:              # a run on stage never dies on a missing package
            print("engine: langgraph not installed (pip install -e agent[graph]), using the native loop")
            engine = "native"
    if engine == "langgraph":
        from .graph import run_graph
        end = run_graph(run)
    else:
        end = run.run()
    log("engine", engine=engine)
    print(f"\n{end.value} · engine {engine} · timings {run.ctx['timings']}")
    if end == S.FAILED:
        print(run.ctx.get("error"))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
