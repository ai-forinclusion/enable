---
name: milestone-gate
description: Close a milestone (M1–M5) of the A11y Agent build. Use when a milestone's code is written, before telling the user it is done.
---

# Milestone gate

The user's rule: at the end of each milestone, **run it, show the output, and wait for "go"**.

1. Run the milestone's command (`make scan`, `make fix`, `make verify`, later `make demo`) and `make test`.
   Paste the real console output (trimmed), never a paraphrase of what "should" happen.
2. List what did NOT run or is only tested against the mock LLM, and why.
3. Update `CLAUDE.md` / `AGENTS.md` milestone checkboxes and the README status line.
4. Commit with a real message (`M<n>: …`), push to `v2`. Never rewrite history, never force-push.
5. Post: outcome first, output block, honest gaps, then "Reply **go** for M<n+1> (…)". Then stop and wait.
