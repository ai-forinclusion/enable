"""Seeded-barrier benchmark on real open-source React apps.

For each app: copy it, wire the line-tagging plugin, run the agent once on the original (pre-existing issues),
then plant known barriers ("seeds") and run it again. Every number in the output is measured by this script:
  - detection: a finding of the seed's rule within ±2 lines of the seeded element (or anywhere, for page-level rules)
  - fixed:     that finding is in a fix the verifier KEPT (or resolved by another kept fix)
  - kept fixes and dropped fixes are listed with their diffs, for a human to judge precision.

usage: .venv/bin/python scripts/bench.py SRC_DIR WORK_DIR [app ...]
SRC_DIR holds the downloaded sources (cv/package/template-react-ts, rr/examples/{auth,notes,modal}).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
PY = HOME / ".venv" / "bin" / "python"

# app: (source path, pages, seeds). A seed: file, old text, new text, rule, anchor text (in the seeded file; None = page level)
APPS: dict[str, dict] = {
    "vite-react-ts": {
        "src": "cv/package/template-react-ts", "label": "Vite React-TS template (vitejs/vite)",
        "pages": [{"id": "home", "path": "/", "title": "Vite + React"}],
        "seeds": [
            ("src/App.tsx", 'className="framework" alt="React logo" />', 'className="framework" />',
             "image-alt", 'className="framework" />'),
            ("src/App.tsx", "Count is {count}\n", '<svg width="16" height="16" aria-hidden="true"><path d="M8 2v12M2 8h12" /></svg>\n',
             "button-name", '<button\n          type="button"\n          className="counter"'),
            ("src/App.css", None, "\n#center p { color: #c9c9c9; }\n", "color-contrast", "<p>\n            Edit <code>"),
        ],
    },
    "rr-auth": {
        "src": "rr/examples/auth", "label": "React Router v6 example: auth",
        "pages": [{"id": "public", "path": "/", "title": "Public"}, {"id": "login", "path": "/login", "title": "Login"}],
        "seeds": [
            ("src/App.tsx", '<label>\n          Username: <input name="username" type="text" />\n        </label>',
             'Username: <input name="username" type="text" />', "label", '<input name="username"'),
            ("src/App.tsx", '<button type="submit">Login</button>',
             '<button type="submit"><svg width="16" height="16" aria-hidden="true"><path d="M2 8h12" /></svg></button>',
             "button-name", '<button type="submit">'),
            ("index.html", '<html lang="en">', "<html>", "html-has-lang", None),
        ],
    },
    "rr-notes": {
        "src": "rr/examples/notes", "label": "React Router v6 example: notes",
        "pages": [{"id": "home", "path": "/", "title": "Notes"}, {"id": "new", "path": "/new", "title": "New note"}],
        "seeds": [
            ("src/routes/new.jsx", '<label htmlFor="content">Content</label>', "<span>Content</span>", "label", "<textarea"),
            ("src/routes/new.jsx", '<label>\n          Title\n          <br />\n          <input type="text" name="title" />\n        </label>',
             '<span>Title</span>\n          <br />\n          <input type="text" name="title" />', "label", '<input type="text" name="title"'),
            ("src/index.css", None, "\nbutton { color: #c4c4c4; }\n", "color-contrast", '<button type="submit">Save'),
        ],
    },
    "rr-modal": {
        "src": "rr/examples/modal", "label": "React Router v6 example: modal gallery",
        "pages": [{"id": "home", "path": "/", "title": "Home"}, {"id": "gallery", "path": "/gallery", "title": "Gallery"}],
        "seeds": [
            ("src/App.tsx", "              src={image.src}\n              alt={image.title}\n", "              src={image.src}\n",
             "image-alt", '<img\n              width={200}'),
            ("src/index.css", None, "\nh2 { color: #d3d3d3; }\n", "color-contrast", "<h2>Gallery</h2>"),
        ],
    },
}

VITE_PLUGIN = '''import { transformAsync } from "@babel/core";

async function a11yDataSrc() {
  const { default: dataSrc } = await import(process.env.A11Y_DATA_SRC_PLUGIN!);
  return {
    name: "a11y-data-src", enforce: "pre" as const,
    async transform(code: string, id: string) {
      if (!/\\/src\\/.*\\.[jt]sx$/.test(id)) return null;
      const out = await transformAsync(code, { filename: id, babelrc: false, configFile: false, sourceMaps: true,
        parserOpts: { plugins: ["jsx", "typescript"] }, plugins: [[dataSrc, { root: process.cwd() }]] });
      return out?.code ? { code: out.code, map: out.map as any } : null;
    },
  };
}
'''


def sh(argv: list[str], cwd: Path, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False, **kw)


def wire(app: Path) -> None:
    """Load the plugin in vite.config.ts only when the agent builds (A11Y_DATA_SRC=1). Nothing else in the app changes."""
    p = app / "vite.config.ts"
    s = p.read_text()
    s = s.replace("export default defineConfig({", "export default defineConfig(async () => ({", 1)
    s = re.sub(r"plugins: \[", "plugins: [...(process.env.A11Y_DATA_SRC === '1' ? [await a11yDataSrc()] : []), ", s, count=1)
    s = s.rstrip()
    assert s.endswith(("})", "});")), s[-30:]
    s = s[: s.rfind("})")] + "}));\n"
    lines = s.split("\n")
    last_import = max(i for i, l in enumerate(lines) if l.startswith("import "))
    lines.insert(last_import + 1, VITE_PLUGIN)
    p.write_text("\n".join(lines))


def git(app: Path, *args: str) -> None:
    r = sh(["git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid", *args], app)
    assert r.returncode == 0, r.stderr


def run_agent(app: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    import socket
    with socket.socket() as sock:   # a preview left over from an interrupted run would answer for the wrong app
        assert sock.connect_ex(("127.0.0.1", 4173)) != 0, "port 4173 is busy: stop the old preview first"
    # our own demo team key (covers ai-forinclusion/*): these copies count as ours, so fixes and verification run
    env = {**os.environ, "A11Y_LICENSE": (HOME / ".a11y" / "license").read_text().strip(),
           "GITHUB_REPOSITORY": f"ai-forinclusion/bench-{app.name}"}
    t0 = time.monotonic()
    r = sh([str(PY), "-m", "a11y_agent.orchestrator", "--repo", str(app), "--until", "REPORT"], HOME, env=env, timeout=900)
    secs = round(time.monotonic() - t0, 1)
    (out / "stdout.txt").write_text(r.stdout + "\n--- stderr ---\n" + r.stderr[-4000:])
    res: dict = {"seconds": secs, "exit": r.returncode, "findings": [], "units": [], "resolved": []}
    rep = HOME / "reports"
    if (rep / "findings.json").exists():
        res["findings"] = json.loads((rep / "findings.json").read_text())
    if (rep / "verification.json").exists():
        v = json.loads((rep / "verification.json").read_text())
        res["units"], res["resolved"] = v.get("units", []), v.get("resolved_by_other_fix", [])
    log = rep / "agent-log.jsonl"
    recs = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    answers = [c for c in recs if c.get("event") in ("llm_ok", "llm_invalid")]
    res["llm_calls"] = len(answers)
    res["llm_tokens"] = sum(int(c.get("tokens") or 0) for c in answers)
    res["providers"] = sorted({c.get("provider") for c in answers if c.get("provider")})
    res["usd"] = max([float(c.get("usd") or 0) for c in answers] or [0.0])   # live API cost (free tiers count 0)
    for f in ("findings.json", "verification.json", "pr-body.md", "agent-log.jsonl"):
        if (rep / f).exists():
            shutil.copy(rep / f, out / f)
    return res


def anchor_line(app: Path, rel: str, text: str) -> int:
    s = (app / rel).read_text()
    i = s.find(text)
    assert i >= 0, f"anchor not found in {rel}: {text!r}"
    return s[:i].count("\n") + 1


def at(f: dict, rel: str, line: int) -> bool:
    """The element the browser flagged (its data-src), within 2 lines of the seeded one."""
    src = f.get("data_src") or ""
    if ":" not in src or src.startswith("html:"):
        return False
    path, _, n = src.rpartition(":")
    return path.endswith(rel) and n.isdigit() and abs(int(n) - line) <= 2


def jsx_file(seed: tuple) -> str:
    """The file where the element lives: the CSS seeds point at the element's JSX file."""
    return {"src/App.css": "src/App.tsx", "src/index.css": None}.get(seed[0], seed[0]) or ""


TAG = os.environ.get("BENCH_TAG", "")


def score(name: str, a: dict, app: Path, base: dict, seeded: dict) -> dict:
    kept = [u for u in seeded["units"] if u.get("status") == "kept"]
    kept_ids = {i for u in kept for i in u.get("finding_ids", [])} | set(seeded["resolved"])
    rows = []
    for seed in a["seeds"]:
        _rel, _o, _n, rule, anchor = seed
        jf = jsx_file(seed)
        if anchor is None:
            hits = [f for f in seeded["findings"] if f["rule"] == rule]
            where = "page"
        else:
            files = [jf] if jf else [s0[0] for s0 in a["seeds"] if s0[0].endswith((".tsx", ".jsx"))]
            line = None
            for fr in files:
                try:
                    line, jf = anchor_line(app, fr, anchor), fr
                    break
                except AssertionError:
                    continue
            assert line, f"{name}: anchor not found: {anchor!r}"
            hits = [f for f in seeded["findings"] if f["rule"] == rule and at(f, jf, line)]
            where = f"{jf}:{line}"
        fixed = any(h["id"] in kept_ids for h in hits)
        rows.append({"rule": rule, "where": where, "detected": bool(hits), "fixed": fixed,
                     "status": [h.get("status") for h in hits], "reason": [h.get("reason") for h in hits], "ids": [h["id"] for h in hits]})
        print(f"  seed {rule:15} {where:28} detected={bool(hits)} fixed={fixed} {[h.get('status') for h in hits]}", flush=True)
    return {"app": name, "label": a["label"], "original": {k: base[k] for k in ("seconds", "exit", "llm_calls", "usd") if k in base},
                    "original_findings": len(base["findings"]),
                    "original_rules": sorted({f["rule"] for f in base["findings"]}),
                    "seeded": {k: seeded[k] for k in ("seconds", "exit", "llm_calls", "llm_tokens", "providers", "usd")},
                    "seeded_findings": len(seeded["findings"]),
                    "seeds": rows,
                    "kept_units": [{"file": u["file"], "ids": u.get("finding_ids"), "backend": u.get("backend"), "diff": u.get("diff")} for u in kept],
                    "dropped_units": [{"file": u["file"], "ids": u.get("finding_ids"), "error": u.get("error"),
                                       "checks": {k: v for k, v in (u.get("checks") or {}).items() if k != "critic"}}
                                      for u in seeded["units"] if u.get("status") != "kept"]}


def main() -> None:
    src, work = Path(sys.argv[1]), Path(sys.argv[2])
    names = sys.argv[3:] or list(APPS)
    summary = []
    for name in names:
        a = APPS[name]
        app = work / name
        if TAG:   # second pass (e.g. with an AI key): same seeded copy, same original findings, one more run
            base = {"seconds": None, "exit": None, "llm_calls": None, "usd": None,
                    "findings": json.loads((work / "_out" / name / "original" / "findings.json").read_text())}
            print(f"=== {name}: seeded, pass {TAG}", flush=True)
            seeded = run_agent(app, work / "_out" / name / f"seeded-{TAG}")
            summary.append(score(name, a, app, base, seeded))
            continue
        if app.exists():
            shutil.rmtree(app)
        shutil.copytree(src / a["src"], app, ignore=shutil.ignore_patterns("node_modules", "dist"))
        wire(app)
        (app / "a11y.config.json").write_text(json.dumps(
            {"app_dir": ".", "src_dir": "src", "base_url": "http://localhost:4173", "build": "npx vite build",
             "serve": "npx vite preview --port {port} --strictPort", "pages": a["pages"]}, indent=2))
        r = sh(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], app, timeout=600)
        assert r.returncode == 0, r.stderr[-2000:]
        r = sh(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error", "--no-save", "@babel/core@7"], app, timeout=600)
        assert r.returncode == 0, r.stderr[-2000:]
        (app / ".gitignore").write_text("node_modules\ndist\n")
        git(app, "init", "-q")
        git(app, "add", "-A")
        git(app, "commit", "-qm", "original")
        print(f"\n=== {name}: original", flush=True)
        base = run_agent(app, work / "_out" / name / "original")
        print(f"  {len(base['findings'])} finding(s), {base['seconds']} s, exit {base['exit']}", flush=True)

        # plant the seeds, then run again
        for rel, old, new, _rule, _anchor in a["seeds"]:
            p = app / rel
            s = p.read_text()
            if old is None:
                s += new
            else:
                assert s.count(old) == 1, f"{name}: seed text not unique in {rel}: {old[:40]!r}"
                s = s.replace(old, new)
            p.write_text(s)
        git(app, "commit", "-qam", "seed barriers")
        print(f"=== {name}: seeded ({len(a['seeds'])} barriers)", flush=True)
        seeded = run_agent(app, work / "_out" / name / "seeded")
        summary.append(score(name, a, app, base, seeded))
    (work / "_out" / f"summary{'-' + TAG if TAG else ''}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print("\nsummary written in", work / "_out")


if __name__ == "__main__":
    main()
