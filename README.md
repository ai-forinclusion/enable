# ♿ A11y Agent (v2)

[![CI](https://github.com/ai-forinclusion/enable/actions/workflows/ci.yml/badge.svg)](https://github.com/ai-forinclusion/enable/actions/workflows/ci.yml) [![A11y Agent](https://github.com/ai-forinclusion/enable/actions/workflows/a11y.yml/badge.svg)](https://github.com/ai-forinclusion/enable/actions/workflows/a11y.yml) ![ruff](https://img.shields.io/badge/lint-ruff-informational) ![mypy](https://img.shields.io/badge/types-mypy-informational)

GitHub Action that, on every pull request, tests a web app the way disabled users would, fixes safe
accessibility barriers with AI, verifies every fix independently, and opens a draft PR with evidence.
Built for **Arabic and French**, right-to-left pages included.

> Status: **M5 done**: `.github/workflows/a11y.yml` runs on every PR and opens a draft PR with the verified fixes and evidence. `make demo` runs the full loop locally in about 60 s.
> The Node prototype that already runs on PRs lives in `legacy/node-agent/` (and on `main`).

## Quick start

```bash
make setup      # npm + demo-app + Python venv (agent)
make scan       # build with data-src → vite preview :4173 → reports/scan.json
make fix        # BUILD → PERCEIVE → LOCATE → FIX: diffs in reports/fixes/, working tree untouched
make verify     # … → VERIFY → RETRY → REPORT: reports/pr-body.md + reports/a11y-fix.patch
make demo       # the pitch run: full loop + persona table + timing
make lint       # ruff + mypy (also in CI on every PR)
make test       # babel plugin tests + 54 Python tests
```

## Use it in your project (one step)

```yaml
# .github/workflows/a11y.yml in YOUR repo
on: pull_request
permissions: { contents: write, pull-requests: write }
jobs:
  a11y:
    if: ${{ !startsWith(github.head_ref, 'a11y-fix/') }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { ref: "${{ github.head_ref }}", fetch-depth: 0, persist-credentials: false }
      - uses: ai-forinclusion/enable@v1        # or @main until the v1 tag exists
        with:
          license: ${{ secrets.A11Y_LICENSE }}          # optional: without it, free plan (report only)
          gemini-api-key: ${{ secrets.GEMINI_API_KEY }}  # optional
```

Your project needs `a11y.config.json` and the line-tagging plugin in `vite.config.ts`
([docs/OTHER-PROJECT.md](docs/OTHER-PROJECT.md)). The agent's code comes from the action's ref, never from the PR.
Outputs: `draft-pr-url`, `agent-seconds`, `reports-dir`. The run's report is also written to the job summary.
`.github/workflows/action-selftest.yml` runs the action on a separate copy of the demo app on every change to it.

## Démo : Université Horizon (inscription)

A fictional university registration portal in plain HTML (Arabic RTL + French), with barriers on purpose: `demos/club-site/`.
Real run of the agent, rules only (no AI key), 4 personas:

| Avant | Après l'agent | Copie entièrement corrigée |
|---|---|---|
| ![Avant](demos/club-site/resultats/avant.png) | ![Après l'agent](demos/club-site/resultats/apres-agent.png) | ![Copie corrigée](demos/club-site/resultats/apres-corrige.png) |

- **Après l'agent**: the agent's verified fixes only ([rapport](demos/club-site/resultats/rapport.md), [patch](demos/club-site/resultats/a11y-fix.patch)). Most of them are heard, not seen: field labels, page language and direction, the success message announced to screen readers.
- **Copie entièrement corrigée** (`demos/club-site-corrige/`): the agent's fixes, plus the items left to a human fixed by hand, plus a personal "Lecture" display menu. Measured: 0 axe violations, 8/8 persona tasks succeed.

## Architecture

```
 pull_request ──► .github/workflows/a11y.yml
                   build (data-src="file:line") ► vite preview :4173 ► orchestrator ► draft PR a11y-fix/pr-N
                                                                      │
 orchestrator.py: plain state machine, no LLM                         ▼
 BUILD ► PERCEIVE ► WALK ► AUDIT ► LOCATE ► FIX ► VERIFY ─┬─► REPORT
           │          │       │       │       │      │    └─► RETRY (max 2, same error twice = needs human) ─► FIX
           │          │       │       │       │      └ verifier.py: git worktree ► git apply --check ► npm build
           │          │       │       │       │         ► serve :4174 ► rescan + re-walk ► layout ±4 px ► LLM critic
           │          │       │       │       └ fixer.py: one fixer per FILE, in parallel; unified diff;
           │          │       │       │         guardrails.py (Babel AST before/after) rejects unsafe edits
           │          │       │       └ locator.py: data-src ► text ► class ► id; 0 or >1 matches = needs human
           │          │       └ auditor.py: vision LLM only for alt quality, visible focus, RTL focus order
           │          └ walker.py: blind (ARIA only) / keyboard-only / low vision (200 %, 320 px), keys only
           └ perceiver.py: Playwright + axe-core + ARIA snapshot + lang/dir + Tab walk
 harness.py: per-agent budgets (time, tokens, attempts), path allowlist (src_dir from a11y.config.json), JSONL log
 memory.py:  run_state.json (attempts, exact errors) · repo_memory.json (brand palette, conventions, refused fixes)
 reporter.py / statement.py: PR body, voice preview, draft statement (RGAA + WCAG table, conformance "non déterminé")
```

Design choices:
- **Deterministic spine, LLM at the edges.** The orchestrator, guardrails, success checks and verifier are code.
  The LLM proposes (fixes, alt text, next key) and every answer is strict JSON validated by pydantic, retried once, then marked failed.
- **The fixer never grades itself.** A fix is kept only if, in a fresh worktree, the build passes, the violation is gone,
  nothing new appears, the layout moves ≤ 4 px, and a separate critic agrees.
- **Honest output.** Measured numbers only. Never "compliant", "100 %" or "certified"; what was not tested says so.
- **Works without a key.** Rules cover labels, div→button, lang/dir, contrast (nearest brand color) and status messages;
  alt text and icon names go to "needs human" until `ANTHROPIC_API_KEY` is set.

### Replay mode (safe live demo)
Every AI answer is saved in `.a11y/llm-cache/` (keyed by the exact prompt). `A11Y_LLM_CACHE=replay make demo`
replays a recorded run with no key and no network to the model; a prompt that changed is a miss and is reported as such.
The report always says how many answers were live and how many were replayed. `A11Y_LLM_CACHE=off` disables it.

### Plans and license keys
| Plan | What runs |
|---|---|
| **Free** (no key) | 3 persona walks, axe-core, barriers located in the code, report on the PR. 2 pages. No code proposed. |
| **Team** | + verified fix PRs, vision auditor, draft statement (RGAA + WCAG table). 20 pages. |
| **Enterprise** | + unlimited pages, on-premise. |

Keys are checked **offline**: `A11Y1.<payload>.<Ed25519 signature>`, payload = org, plan, repo patterns, expiry. The agent only
contains our public key, so a key can't be forged or edited, and nothing is sent to us (the client's code never leaves its CI).
The key goes in the `A11Y_LICENSE` secret or the file `.a11y/license`. A bad, expired or other-repo key falls back to Free, and the report says why.
```bash
python -m a11y_agent.license keygen                     # our key pair: put PUBLIC in license.py, keep PRIVATE offline
A11Y_LICENSE_PRIVATE_KEY=… python -m a11y_agent.license issue --org acme --plan team --repos 'acme/*' --days 365
python -m a11y_agent.license verify                     # what this repo is entitled to
```
This repo ships a demo Team license for `ai-forinclusion/*` (expires 2027-12-12).

### GitHub setup
1. Repository secret `ANTHROPIC_API_KEY` **or** `GEMINI_API_KEY` (Anthropic is used if both are set; optional variable `A11Y_MODEL`, Gemini default `gemini-3.6-flash`; free tier allows about 20 calls a day per model, one run uses about 15).
2. Settings → Actions → General → Workflow permissions: **Read and write**, and tick
   **Allow GitHub Actions to create and approve pull requests** (organization and repository).
   Without it, the run still pushes `a11y-fix/pr-N` and comments a compare link.

## Layout

| Path | What |
|---|---|
| `demo-app/` | React + Vite + TS. `/inscription` (FR) and `/facture` (AR, دفع فاتورة) with planted barriers |
| `babel-plugin-data-src/` | Adds `data-src="src/…tsx:line"` to every host JSX element (scan/CI builds only, `A11Y_DATA_SRC=1`) |
| `agent/a11y_agent/perceiver.py` | PERCEIVE: axe-core, ARIA snapshot, lang/dir checks, Tab walk, unreachable clickables, screenshot |
| `agent/a11y_agent/orchestrator.py` | Plain state machine (no LLM): BUILD → PERCEIVE → WALK → AUDIT → LOCATE → FIX → VERIFY → REPORT |
| `agent/a11y_agent/locator.py` | DOM node → `file:line` via `data-src`; fallback text → class → id; 0 or >1 match → needs human; contrast → CSS rule |
| `agent/a11y_agent/fixer.py` | One fixer per file, all files in parallel. `llm` backend (strict JSON, pydantic, retry once) or `rules` backend without a key. Contrast is always math on the brand palette |
| `agent/a11y_agent/guardrails.py` | Babel AST before/after (node). Allows attributes, div/span→button/a, CSS values. Rejects aria-hidden on focusable, role none/presentation on interactive, tabIndex>0, added/removed elements, text, handlers, imports, JS logic |
| `agent/a11y_agent/memory.py` | `reports/run_state.json` (attempts, exact errors, max 2, same error twice → stop) and `.a11y/repo_memory.json` (palette, conventions, refused fixes) |
| `agent/a11y_agent/harness.py` | JSONL log, per-agent budgets (time, tokens, attempts), path allowlist (`src_dir` in `a11y.config.json`, `demo-app/src` here) |
| `a11y.config.json` | App dir, base URL, pages to test |
| `regard/` | Regard, the browser extension for readers (B2C): eye tracking, reading aloud, OCR. Included for licensed organizations through `site/` (`POST /api/regard`). Not part of the Action |

## Planted barriers (demo app)

| Page | Barrier | Detected by (M1) |
|---|---|---|
| both | Icon-only notifications button, no accessible name (`App.tsx`) | axe `button-name` |
| Inscription | Logo `<img>` without `alt` | axe `image-alt` |
| Inscription | CIN input without label | axe `label` |
| Inscription | Low-contrast help text | axe `color-contrast` |
| Inscription | Clickable `<div>` as submit button | Tab walk: `clickable-not-focusable` |
| Facture | Arabic content, `<html lang="fr">`, no `dir="rtl"` (RTL from CSS only) | `lang-mismatch`, `dir-missing` |
| Facture | Bill image without `alt`, amount input without label | axe `image-alt`, `label` |
| Facture | Terms modal traps Tab, ignores Escape, close is a `<div>` | walker (M4); planted-trap test guards it |
| Inscription | News ticker loops forever, even with "reduce motion" on | `motion-ignores-reduce` (2.2.2): left to a human |
| Inscription | Fine print justified, line height 1.1 | `text-justified`, `line-height-tight` (1.4.8): fixed in CSS |
