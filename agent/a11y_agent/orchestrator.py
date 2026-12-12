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
import socket
import subprocess
import time
from enum import Enum
from pathlib import Path
from typing import Any

from . import REPORTS, ROOT
from .fixer import fix_all
from .harness import Log
from .locator import locate
from .perceiver import perceive, summary
from .memory import RunState
from .reporter import pr_body
from .verifier import Server, Verifier, units_from
from . import llm

log = Log("orchestrator")


class S(str, Enum):
    BUILD = "BUILD"; PERCEIVE = "PERCEIVE"; WALK = "WALK"; AUDIT = "AUDIT"; LOCATE = "LOCATE"
    FIX = "FIX"; VERIFY = "VERIFY"; RETRY = "RETRY"; REPORT = "REPORT"; DONE = "DONE"; FAILED = "FAILED"


def _port_open(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


class Run:
    def __init__(self, config: dict[str, Any], stop_after: S = S.REPORT, skip_build: bool = False) -> None:
        self.c = config
        self.stop_after = stop_after
        self.skip_build = skip_build
        self.ctx: dict[str, Any] = {"timings": {}}
        self.preview: Server | None = None

    # -- states ---------------------------------------------------------------------
    def build(self) -> S:
        if not self.skip_build:
            env = {**os.environ, "A11Y_DATA_SRC": "1"}
            r = subprocess.run(["npm", "run", "build"], cwd=ROOT / self.c["app_dir"], env=env, capture_output=True, text=True)
            if r.returncode != 0:
                self.ctx["error"] = "build failed:\n" + (r.stdout + r.stderr)[-2000:]
                return S.FAILED
        port = int(self.c["base_url"].rsplit(":", 1)[1].split("/")[0])
        if not _port_open(port):
            try:
                self.preview = Server(ROOT / self.c["app_dir"], port)
            except RuntimeError as e:
                self.ctx["error"] = str(e)
                return S.FAILED
        return S.PERCEIVE

    def perceive(self) -> S:
        scan = asyncio.run(perceive(self.c))
        (REPORTS / "scan.json").write_text(json.dumps(scan, ensure_ascii=False, indent=2), encoding="utf-8")
        self.ctx["scan"] = scan
        print(summary(scan))
        return S.WALK

    def walk(self) -> S:
        log("not_implemented", state="WALK", milestone="M4")
        return S.AUDIT

    def audit(self) -> S:
        log("not_implemented", state="AUDIT", milestone="M4")
        return S.LOCATE

    def locate(self) -> S:
        fs = locate(self.ctx["scan"], self.c)
        self.ctx["findings"] = fs
        (REPORTS / "findings.json").write_text(json.dumps([f.model_dump() for f in fs], ensure_ascii=False, indent=2), encoding="utf-8")
        return S.FIX

    def fix(self) -> S:
        todo = self.ctx.get("retry") or self.ctx["findings"]
        fixes = asyncio.run(fix_all(todo, overrides=self.c.get("budgets")))
        if self.ctx.get("retry"):
            done = {f.file for f in fixes}
            fixes = [f for f in self.ctx["fixes"] if f.file not in done] + fixes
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
        (REPORTS / "a11y-fix.patch").write_text(res["patch"], encoding="utf-8")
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
        if again and not self.ctx.get("retried"):
            self.ctx["retried"] = True
            self.ctx["retry"] = again
            log("retry", findings=[f.id for f in again])
            return S.FIX
        return S.REPORT

    def report(self) -> S:
        body = pr_body(self.ctx["scan"], self.ctx["verification"], self.ctx["findings"],
                       model=llm.model() if llm.enabled() else None)
        (REPORTS / "pr-body.md").write_text(body, encoding="utf-8")
        return S.DONE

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
                self.ctx["timings"][state.value] = round(time.time() - t0, 2)
                log("exit", state=state.value, next=nxt.value, seconds=self.ctx["timings"][state.value])
                if state == self.stop_after and nxt != S.FAILED:
                    return S.DONE
                state = nxt
            return state
        finally:
            if self.preview:
                self.preview.terminate()


def main() -> None:
    ap = argparse.ArgumentParser(description="A11y Agent orchestrator")
    ap.add_argument("--until", default="REPORT", choices=[s.value for s in S])
    ap.add_argument("--skip-build", action="store_true")
    a = ap.parse_args()
    REPORTS.mkdir(exist_ok=True)
    for f in ("agent-log.jsonl", "run_state.json"):
        (REPORTS / f).unlink(missing_ok=True)
    config = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))
    run = Run(config, S(a.until), a.skip_build)
    end = run.run()
    print(f"\n{end.value} · timings {run.ctx['timings']}")
    if end == S.FAILED:
        print(run.ctx.get("error"))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
