# ♿ A11y Agent (v2)

GitHub Action that, on every pull request, tests a web app the way disabled users would, fixes safe
accessibility barriers with AI, verifies every fix independently, and opens a draft PR with evidence.
Built for **Arabic and French**, right-to-left pages included.

> Status: **M4 done**: `make verify` runs 3 keyboard-only personas (blind, keyboard, low vision 200 % / 320 px) before and after, the vision auditor (when a key is set), fixers, the independent verifier with a second pass, and writes the draft PR body, a voice preview and a draft accessibility statement (RGAA + WCAG table, conformance "non déterminé").
> The Node prototype that already runs on PRs lives in `legacy/node-agent/` (and on `main`).

## Quick start

```bash
make setup      # npm + demo-app + Python venv (agent)
make scan       # build with data-src → vite preview :4173 → reports/scan.json
make fix        # BUILD → PERCEIVE → LOCATE → FIX: diffs in reports/fixes/, working tree untouched
make verify     # … → VERIFY → RETRY → REPORT: reports/pr-body.md + reports/a11y-fix.patch
make test       # babel plugin tests + 32 Python tests
```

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
| `agent/a11y_agent/harness.py` | JSONL log, per-agent budgets (time, tokens, attempts), path allowlist (`demo-app/src` only) |
| `a11y.config.json` | App dir, base URL, pages to test |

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
