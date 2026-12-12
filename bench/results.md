# Benchmark: seeded barriers in 4 real open-source React apps (Dec 12 2026)

Reproduce: download the sources, then `.venv/bin/python scripts/bench.py SRC_DIR WORK_DIR` (rules only, no key),
then once more per app with `GEMINI_API_KEY`, `A11Y_MODEL` and `BENCH_TAG=ai-<app>` (AI pass). Raw output: `bench/runs/`.

**Method.** Each app is copied unchanged except for the line-tagging plugin in `vite.config.ts`. The agent runs once on
the original (pre-existing issues), then we plant 11 known barriers ("seeds") and run it again.
- *Detected*: a finding of the seed's rule on the seeded element (±2 lines), or anywhere for page-level rules.
- *Fixed*: that finding is in a fix the verifier kept (build OK, violation gone in the browser, no new violation, layout ±4px, critic approved).
- *Correct*: each kept diff was read by a person. Small sample, barriers planted by us: this is a sanity check, not a study.

| App (upstream) | Issues already there | Seeds | Detected | Fixed, rules only | Fixed, AI pass |
|---|---|---|---|---|---|
| Vite React-TS template (vitejs/vite) | 10 | 3 | 3 | 0 | 1 |
| React Router v6 `examples/auth` | 14 | 3 | 3 | 0 | 1 |
| React Router v6 `examples/notes` | 5 | 3 | 3 | 2 | 2 |
| React Router v6 `examples/modal` | 10 | 2 | 2 | 0 | 0 (Gemini quota hit, 429) |
| **Total** | **39** | **11** | **11/11** | **2/11** | **4/11** |

- AI pass kept 5 fixes (4 seeds + 1 issue that was already there: `div` → `aside`/`main` landmarks in notes). All 5 judged correct on review.
- Caught before the PR: the verifier dropped 2 AI fixes (Vite icon button, auth heading order); guardrails refused 2 more edits.
- Not fixed, and why: contrast 0/4 (the colour comes from tag or id selectors such as `#center p`, `button`, `h2`; the locator
  only edits class rules, so it hands these to a human); `html-has-lang` on `index.html` (outside `src/`, left to a human);
  auth `label` (the AI edit was refused by guardrails); modal `image-alt` (free-tier quota ran out).
- Time per run, rules only: 5.8 to 29.6 s (median ≈ 10 s, build + browser + verify). AI pass: 47 to 287 s; the long ones
  waited on Gemini free-tier rate limits. 30 model answers, 63,940 tokens for the 4 runs. API cost: $0 (free tier).

**Bugs this benchmark found and fixed:** Gemini answers were cut mid-JSON (its thinking tokens used the output budget), so
every AI fix failed; two unlocated contrast issues on different elements were merged into one finding.
