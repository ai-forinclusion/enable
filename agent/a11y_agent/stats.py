"""Opt-in: send this run's NUMBERS to the client's stats page (site/public/client.html, logged in with the license key).

Only when the client sets A11Y_STATS_URL (Action input `stats-url`) and has a paid license. What leaves the CI is the
dict built by payload(): counts and seconds, the repo name and the PR number. Never code, file names, page text or diffs.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

FIELDS = ("repo", "pr", "issues", "blocking", "fixed", "dropped", "needs_human", "pages",
          "walks", "walks_ok_before", "walks_ok_after", "seconds")


def _pr_number() -> int | None:
    ref = os.environ.get("GITHUB_REF", "")                      # refs/pull/12/merge on pull_request events
    parts = ref.split("/")
    return int(parts[2]) if len(parts) > 2 and parts[1] == "pull" and parts[2].isdigit() else None


def payload(repo: str, scan: dict[str, Any], verification: dict[str, Any], findings: list[Any],
            seconds: float) -> dict[str, Any]:
    units = verification.get("units", [])
    after = verification.get("after_scan") or {}
    before_w, after_w = scan.get("walks", []), after.get("walks", [])
    counts = (scan.get("triage") or {}).get("counts") or {}
    fixed = {i for u in units if u.get("status") == "kept" for i in u.get("finding_ids", [])} | set(verification.get("resolved_by_other_fix", []))
    ids = {getattr(f, "id", None) for f in findings}
    out = {
        "repo": repo, "pr": _pr_number(),
        "issues": len(findings),
        "blocking": int(counts.get("bloquant", 0)),
        "fixed": len(fixed & ids),
        "dropped": sum(1 for u in units if u.get("status") != "kept"),
        "needs_human": len(ids - fixed),          # same count as the PR body's "À traiter par un humain"
        "pages": len(scan.get("pages", [])),
        "walks": len(before_w),
        "walks_ok_before": sum(1 for w in before_w if w.get("success")),
        "walks_ok_after": sum(1 for w in after_w if w.get("success")) if after_w else sum(1 for w in before_w if w.get("success")),
        "seconds": round(seconds),
    }
    assert set(out) == set(FIELDS)
    return out


def send(data: dict[str, Any], key: str, url: str | None = None, timeout: float = 10) -> str:
    """Never fails the run: returns a short status for the log."""
    url = url or os.environ.get("A11Y_STATS_URL")
    if not url:
        return "off"
    if not url.startswith("https://") and not url.startswith("http://127.0.0.1") and not url.startswith("http://localhost"):
        return "refused: stats-url must be https"
    req = urllib.request.Request(url.rstrip("/"), data=json.dumps(data).encode(), method="POST",
                                 headers={"content-type": "application/json", "authorization": f"Bearer {key}",
                                          "user-agent": "a11y-agent/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return f"sent ({r.status})"
    except Exception as e:   # the stats page being down must not break a PR check
        return f"not sent: {type(e).__name__}: {str(e)[:120]}"
