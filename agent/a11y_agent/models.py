"""Shared data models. Every LLM output is validated against one of these (strict JSON)."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Finding(BaseModel):
    id: str
    rule: str
    source: Literal["axe", "lang", "keyboard", "walker", "auditor", "reading"]
    impact: str | None = None
    wcag: list[str] = []
    help: str = ""
    pages: list[str] = []
    element_html: str = ""
    data_src: str | None = None
    file: str | None = None          # repo-relative, e.g. demo-app/src/pages/Facture.tsx
    line: int | None = None
    status: Literal["located", "needs_human"] = "located"
    reason: str | None = None
    data: dict[str, Any] = {}


# --- Fixer LLM contract ------------------------------------------------------------------

class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    finding_id: str
    line: int = Field(description="1-based line where `old` starts")
    old: str = Field(min_length=1, description="exact text currently in the file (may span lines)")
    new: str
    why: str = Field(max_length=300)


class FixerOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    edits: list[Edit]
    skipped: list[dict[str, str]] = Field(default_factory=list,
                                          description="[{finding_id, reason}] for findings left to a human")


class FileFix(BaseModel):
    file: str
    backend: Literal["llm", "rules", "rules+llm"]
    findings: list[str]
    fixed: list[str] = []
    also: dict[str, list[str]] = {}   # finding id -> other findings fixed by the same edit
    diff: str
    edits: list[Edit]
    skipped: list[dict[str, str]] = []
    guardrails: dict[str, Any] = {}
    error: str | None = None
    by_llm: list[str] = []            # finding ids whose edits the LLM wrote (they need the critic)
