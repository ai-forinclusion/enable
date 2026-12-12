---
name: a11y-demo-run
description: Run the A11y Agent pipeline end to end on the demo app and read the results. Use before a demo, after any change to agent/ or demo-app/, or when asked "does it still work?".
---

# Run the A11y Agent demo

1. Preconditions: `make setup` done once. Port 4173 and 4174 free (`pgrep -fa "vite preview"`; kill stale ones).
   Browser: Playwright Chromium or `CHROME_PATH` (system Chrome/Edge).
2. `make test` (needs no API key). If anything fails, stop and fix before demoing.
3. `make verify` runs BUILD → PERCEIVE → (WALK/AUDIT from M4) → LOCATE → FIX → VERIFY → RETRY → REPORT.
4. Read, in this order:
   - console: `KEPT` / `DROPPED` per fix, with the drop reason;
   - `reports/pr-body.md` (draft PR body), `reports/a11y-fix.patch` (combined diff of kept fixes);
   - `reports/verification.json` (per-unit checks), `reports/agent-log.jsonl` (every state and agent).
5. Report to the user with measured numbers only. Never say "compliant", "100%" or "certified".
   Say which steps did not run (e.g. critic without `ANTHROPIC_API_KEY`, M4 personas).

With a key: `export ANTHROPIC_API_KEY=… A11Y_MODEL=claude-sonnet-5-5` before `make verify`; the fixer switches
from `rules` to `llm` and the critic runs.
