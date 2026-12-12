"""Shared harness: JSONL logs for every agent (budgets and path allowlist arrive in M2)."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from . import REPORTS


class Log:
    """Append-only JSONL log, one file per run: reports/agent-log.jsonl."""

    def __init__(self, agent: str, path: Path | None = None) -> None:
        self.agent = agent
        self.path = path or REPORTS / "agent-log.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, event: str, **data: Any) -> None:
        rec = {"t": round(time.time(), 3), "agent": self.agent, "event": event, **data}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
