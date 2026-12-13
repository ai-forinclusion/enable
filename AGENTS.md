# A11y Agent — context for AI assistants and teammates

AI for Inclusion hackathon (Tunis, Paris Dauphine Tunis · EY · UNDP), Dec 11–13 2026.
**Code freeze: Sunday Dec 13, 11:00 (UTC+1).** Pitch 5 min + 4 min Q&A. Projects must be built on site:
make real commits, never rewrite history.

## Product
A GitHub Action that, on every pull request, tests a web app the way disabled users would, fixes safe
accessibility barriers with AI, verifies every fix independently, and opens a **draft** PR with evidence.
Edge vs existing scanners: persona task-completion testing, Arabic/French + RTL, a verifier separate from
the fixers, coded guardrails. Pitch line: "A blind student cannot register at university online today.
After one commit, she can, and we prove it."

## Honesty rules (non-negotiable)
- Never print "compliant", "conforme", "100%" or "certified". Report measured numbers only.
- Never fake or hardcode results. If a step fails or did not run, the report says so.
- Accessibility statements: conformance = "not determined, full audit required"; non-automatable criteria = "Not evaluated".

## Layout
| Path | What |
|---|---|
| `demo-app/` | React + Vite + TS. `/inscription` (FR) and `/facture` (AR, دفع فاتورة). Barriers are PLANTED on purpose — do not fix them by hand |
| `babel-plugin-data-src/` | Adds `data-src="src/…tsx:line"` to host JSX elements when `A11Y_DATA_SRC=1` (scan/CI builds only) |
| `agent/a11y_agent/` | Python 3.11 package (see pipeline below) |
| `a11y.config.json` | App dir, base URL (:4173), pages |
| `.a11y/repo_memory.json` | Brand palette, conventions, refused fixes |
| `reports/` | Generated: scan.json, findings.json, fix.json, fixes/*.diff, run_state.json, agent-log.jsonl |
| `regard/` | Regard browser extension (B2C, Manifest V3, no build step). Separate from the agent; linked by `site/netlify/functions/regard.mts` |
| `legacy/node-agent/` | v1 Node prototype (still live on `main`); fallback demo only |

## Pipeline (orchestrator.py, plain state machine, no LLM decides flow)
BUILD → PERCEIVE → WALK → AUDIT → LOCATE → FIX → VERIFY → (RETRY | REPORT)
- `perceiver.py` Playwright + injected axe.min.js + `locator.ariaSnapshot()` + lang/dir checks + Tab walk.
- `locator.py` DOM node → file:line via data-src; fallback text → class → id; 0 or >1 match → needs human.
- `fixer.py` one fixer per FILE, all files in parallel (asyncio). `llm` backend (Anthropic, strict JSON via
  pydantic, retry once) or `rules` backend when no key. Contrast = nearest brand-palette color, pure math.
- `guardrails.py` Babel AST before/after (node `js/jsx_shape.mjs`). Allows attribute changes, div/span →
  button/a, CSS values. Rejects aria-hidden on focusable, role none/presentation on interactive, tabIndex > 0,
  added/removed elements, visible text, handlers (one exception: onKeyDown → Escape calls the existing
  close function), imports, JS logic. AI-written fixes are kept only if the AI critic approved them.
- `verifier.py` git worktree → git apply --check → npm build → :4174 → rescan → layout (±4px) → LLM critic.
- `memory.py` run_state (max 2 attempts, same error twice → needs human) + repo memory.
- `harness.py` JSONL log, per-agent budgets (time, tokens, attempts), path allowlist (`src_dir` in `a11y.config.json`, `demo-app/src` here).
- M4: `walker.py` (LLM, keyboard-only, 25 steps max; personas blind / keyboard-only / low-vision 200% zoom
  320px), `auditor.py` (vision LLM only for alt quality, visible focus, RTL focus order). M3: `reporter.py`.

## LLM rules
Anthropic Python SDK. Model from `A11Y_MODEL` (default claude-sonnet-5-5), key from `ANTHROPIC_API_KEY`.
Every LLM output is strict JSON validated with pydantic; invalid → retry once → mark failed. Each agent gets
only its own tools. Tests use a mock Messages API (`agent/tests/mock_anthropic.py`, `A11Y_LLM_BASE_URL`).

## Commands
```bash
make setup   # npm + demo-app + .venv with agent[dev,llm]
make scan    # build with data-src → preview :4173 → reports/scan.json
make fix     # BUILD → PERCEIVE → LOCATE → FIX (diffs only, working tree untouched)
make test    # babel plugin tests + Python tests (needs no API key)
```
Browser: Playwright Chromium, or set `CHROME_PATH` (falls back to system Chrome/Edge).

## Milestones (user says "go" between each; show output at the end of each)
- [x] M1 demo-app + data-src plugin + perceiver, `make scan`
- [x] M2 locator + parallel per-file fixers + guardrails + memory, `make fix`
- [x] M3 verifier (build, rescan, layout, critic, retry loop) + reporter PR body
- [x] M4 walker (3 personas) + auditor + voice preview + statement draft (RGAA + ACR)
- [x] M5 GitHub Action opens a real draft PR (< 90 s), README architecture, `make demo`

## Conventions
- Branch `v2` is the rebuild; `main` keeps the working v1 demo until v2 is better.
- Commit small, real, timestamped commits. No force-push, no history rewrite.
- Repo: github.com/ai-forinclusion/enable (private).

## Claude cost controls (user has a $10 API budget)
- `llm.ask_json(..., tier=)`: "cheap" = Haiku 5.5 (walker steps, simplifier, Amira), "smart" = Sonnet 5.5 (fixer, critic, auditor).
- System prompt cached (`cache_control`), thinking off, hard cap per run `A11Y_MAX_USD` (default 0.40 $): past it, rules only.
- Every live answer is recorded in `.a11y/llm-cache`; rehearse with `A11Y_LLM_CACHE=replay make demo` ($0).
