# Stage runbook: A11y Agent demo (5 min pitch, ~2 min demo)

One page. Pick the plan **at the venue**, after the Wi-Fi check. Switching costs one click: every plan uses the same tabs.

| Plan | When | What runs live |
|---|---|---|
| **A: live CI** | Wi-Fi works, `gh` is logged in, last night's dry run finished in < 3 min | Open the PR on stage; the Action opens the draft fix PR while you talk |
| **B: recorded PR** | Wi-Fi shaky, or the Action is not done 30 s before you need it | Nothing: show the draft PR recorded last night |
| **C: offline** | No network at all | Local files only: NVDA video, `reports/pr-body.md`, before/after screenshots |

Rule: **start in A, fall back to B without comment.** The audience never needs to know which plan ran.

---

## Tonight (in this order)

1. **Write access.** The repo owner adds you as collaborator (Write). Check: `git push origin main` succeeds (it carries the Windows fixes).
2. **Repo settings** (owner): Settings → Actions → General → Workflow permissions: *Read and write* + *Allow GitHub Actions to create and approve pull requests* (organization **and** repository). Secret `ANTHROPIC_API_KEY` set (Gemini as fallback: `GEMINI_API_KEY`).
3. **Dry run of Plan A** with a throwaway branch (same steps as on stage, below). Note the Action's duration: ______ s. If it is over 3 min, Plan A is off; use B.
4. **Record the Plan B PR.** Keep the PR and the `a11y-fix/pr-N` draft PR from the dry run open. Write the URL here: ______________________
5. **Prepare the stage branch** (do not open the PR):
   ```powershell
   git switch main; git pull
   git switch -c demo/live
   ```
   Make one small visible change in `demo-app/src/pages/Inscription.tsx` (e.g. the year text), then:
   ```powershell
   git commit -am "Inscription : nouvelle année universitaire"; git push -u origin demo/live
   ```
6. **Re-record the AI replay cache on the presenting laptop** (so Plan C replays the auditor too):
   ```powershell
   $env:ANTHROPIC_API_KEY="<key>"; .venv\Scripts\python -m a11y_agent.orchestrator --until REPORT
   ```
   Then check offline: `$env:A11Y_LLM_CACHE="replay"`, unset the key, run again; the PR body footer must say "réponses IA rejouées" and no "Auditeur vision … non exécuté" line.
7. **NVDA recording** (Plan A, B and C all use it): record the *before* app (`main`) and the *after* app (`main` + `reports/a11y-fix.patch`) with NVDA, Tab only, ≤ 30 s each. Save as `before.mp4` / `after.mp4` on the desktop, not only in the cloud.
8. **Open the tabs** (keep them open overnight is fine):
   1. Demo app, broken (from `main`): `cd demo-app; npm run build; npx vite preview` → http://localhost:4173/inscription
   2. GitHub: the *compare* page for `demo/live` (ready to click **Create pull request**)
   3. The Plan B draft PR (from step 4)
   4. NVDA videos in a local player
   5. `reports/statement.md` (RGAA draft)

---

## On stage

| Time | Plan A (live) | Plan B / C | Say (idea, not script) |
|---|---|---|---|
| 0:00 | Click **Create pull request** for `demo/live` | (skip) | "A developer pushes a change. A11y Agent starts on its own." |
| 0:05 | NVDA **before** video | same | "This is what Amira, a blind student, hears. The register button does not exist for her." |
| 0:35 | Back to the PR: agent comment appears (~90 s total; talk over it) | Open the Plan B draft PR | "The agent tried the real task as 3 personas: blind, keyboard-only, low vision. All 3 blocked." |
| 1:05 | Open the draft fix PR: persona table ❌ → ✅, then one diff | same | "Smallest possible edits. A second agent, which does not trust the first, rebuilt the app and re-ran the task." |
| 1:30 | NVDA **after** video | same | "And this is what Amira hears now." |
| 1:50 | `statement.md` | same | "The accessibility statement is pre-filled. Conformance: not determined. We say what we did not test." |

**Switch trigger for A → B:** at 1:00, if the agent comment is not on the PR yet, open tab 3 instead. Do not wait on stage.

## Never say
"compliant", "conforme", "100 %", "certified", "0 violations". Say the measured numbers from the PR: "13 of 13 automatically detected barriers fixed and verified on the demo app" (re-check the number in tonight's PR before saying it).

<!-- CI dry run, 2026-12-12 -->
