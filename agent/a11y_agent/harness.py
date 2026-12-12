"""Shared harness: JSONL logs, per-agent budgets and the path allowlist.

Every agent runs inside a Budget (wall time, LLM tokens, attempts). An agent that exceeds
its budget stops with BudgetExceeded and the finding is marked "needs human". No agent may
write outside ALLOWED_ROOTS ("src_dir" in a11y.config.json).
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import REPORTS, ROOT


def _allowed_roots(config: Path = ROOT / "a11y.config.json") -> list[Path]:
    """The app's source folder from a11y.config.json ("src_dir"): the only place an agent may write."""
    src = json.loads(config.read_text(encoding="utf-8")).get("src_dir") if config.exists() else None
    if not src:
        raise RuntimeError(f"{config}: set \"src_dir\" (the folder the agent may edit)")
    root = (ROOT / src).resolve()
    if not root.is_relative_to(ROOT.resolve()) or root == ROOT.resolve():
        raise RuntimeError(f"src_dir {src!r} must be a folder inside the repository, not the repository itself")
    return [root]


ALLOWED_ROOTS = _allowed_roots()


class Log:
    """Append-only JSONL log shared by all agents: reports/agent-log.jsonl."""

    def __init__(self, agent: str, path: Path | None = None) -> None:
        self.agent = agent
        self.path = path or REPORTS / "agent-log.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, event: str, **data: Any) -> None:
        rec = {"t": round(time.time(), 3), "agent": self.agent, "event": event, **data}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class Budget:
    agent: str
    seconds: float = 60.0
    tokens: int = 20_000
    attempts: int = 2
    started: float = field(default_factory=time.monotonic)
    used_tokens: int = 0
    used_attempts: int = 0

    def check(self) -> None:
        if time.monotonic() - self.started > self.seconds:
            raise BudgetExceeded(f"{self.agent}: time budget {self.seconds}s exceeded")
        if self.used_tokens > self.tokens:
            raise BudgetExceeded(f"{self.agent}: token budget {self.tokens} exceeded ({self.used_tokens})")

    def spend_tokens(self, n: int) -> None:
        self.used_tokens += n
        self.check()

    def attempt(self) -> None:
        self.used_attempts += 1
        if self.used_attempts > self.attempts:
            raise BudgetExceeded(f"{self.agent}: attempt budget {self.attempts} exceeded")
        self.check()


# Defaults per agent (overridable in a11y.config.json "budgets").
BUDGETS = {
    "fixer": dict(seconds=90, tokens=30_000, attempts=2),
    "walker": dict(seconds=120, tokens=60_000, attempts=1),
    "narrator": dict(seconds=60, tokens=8_000, attempts=1),
    "triage": dict(seconds=60, tokens=12_000, attempts=1),
    "auditor": dict(seconds=60, tokens=20_000, attempts=1),
    "critic": dict(seconds=60, tokens=15_000, attempts=1),
}


def budget(agent: str, overrides: dict[str, Any] | None = None) -> Budget:
    return Budget(agent, **{**BUDGETS.get(agent, {}), **((overrides or {}).get(agent, {}))})


def allowed(path: str | Path) -> bool:
    """True only for files inside an allowed root (no '..' tricks, no symlinks out)."""
    p = (ROOT / path).resolve() if not Path(path).is_absolute() else Path(path).resolve()
    return any(p.is_relative_to(r.resolve()) for r in ALLOWED_ROOTS)


def assert_allowed(path: str | Path) -> None:
    if not allowed(path):
        raise PermissionError(f"path outside allowlist: {path}")
