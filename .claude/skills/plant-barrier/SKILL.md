---
name: plant-barrier
description: Add a new planted accessibility barrier to demo-app and make sure the agent detects it. Use when extending the demo with a new barrier type.
---

# Plant a barrier in the demo app

Barriers in `demo-app/` are intentional. Never fix them by hand: the agent must find and fix them.

1. Add the barrier in `demo-app/src/…` with a `// PLANTED barrier:` comment saying what it breaks.
   Keep sighted UX unchanged (it must look fine; that is the point of the pitch).
2. Arabic page (`/facture`) text in Arabic, French page (`/inscription`) in French.
3. `make scan` and check the new finding appears in `reports/scan.json` with a correct `data_src` file:line.
4. Add an assertion to `agent/tests/test_perceiver.py` (detection) so the demo cannot drift.
5. Decide who fixes it: a deterministic rule in `fixer.rule_edits`, the LLM fixer, or "needs human".
   If a fix would need anything beyond attributes, div/span→button/a or CSS values, the guardrails will
   reject it — that is correct; report it as needs human.
6. Update the "Planted barriers" table in `README.md`.
