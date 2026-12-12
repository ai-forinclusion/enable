# ♿ A11y Agent (v2)

GitHub Action that, on every pull request, tests a web app the way disabled users would, fixes safe
accessibility barriers with AI, verifies every fix independently, and opens a draft PR with evidence.
Built for **Arabic and French**, right-to-left pages included.

> Status: **M1 done** — demo app with planted barriers, `babel-plugin-data-src`, perceiver (`make scan`).
> The Node prototype that already runs on PRs lives in `legacy/node-agent/` (and on `main`).

## Quick start

```bash
make setup      # npm + demo-app + Python venv (agent)
make scan       # build with data-src → vite preview :4173 → reports/scan.json
make test       # babel plugin tests + perceiver smoke tests
```

## Layout

| Path | What |
|---|---|
| `demo-app/` | React + Vite + TS. `/inscription` (FR) and `/facture` (AR, دفع فاتورة) with planted barriers |
| `babel-plugin-data-src/` | Adds `data-src="src/…tsx:line"` to every host JSX element (scan/CI builds only, `A11Y_DATA_SRC=1`) |
| `agent/a11y_agent/perceiver.py` | PERCEIVE: axe-core, ARIA snapshot, lang/dir checks, Tab walk, unreachable clickables, screenshot |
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
