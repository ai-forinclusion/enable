---
name: review-a11y-fix
description: Review a fix proposed by A11y Agent (a diff in reports/ or a draft PR) before a human merges it. Use when asked whether an agent fix is safe or correct.
---

# Review an A11y Agent fix

Check, in order, and say which checks you could actually run:

1. **Scope:** only files under `demo-app/src`; only attributes, `<div>/<span>` → `<button type="button">/<a>`,
   or CSS values. Run `python -m a11y_agent.guardrails`-equivalent via `guardrails.check(file, before, after)`.
2. **Correctness for the user:** does the fix help the persona it claims (blind, keyboard-only, low-vision)?
   - alt text says what the image means for the task, in the page language, not "image"/file names;
   - labels match the visible text (WCAG 2.5.3 label in name);
   - `lang`/`dir` match the content (Arabic → `lang="ar" dir="rtl"`).
3. **Evidence:** in `reports/verification.json` the unit is `kept`, `violation_gone` is true, build/layout ok,
   and the critic status is stated (it is `not_run` without an API key).
4. **No regressions:** no new axe rule on the same file; layout moved ≤ 4 px.
5. If a human rejects a fix, record it with `RepoMemory().refuse(rule, file, signature, why)` so the agent
   never proposes it again.
