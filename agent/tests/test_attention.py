"""Attention / dyslexia persona: reading and motion checks, their CSS fixes, and the reflow rule of the layout check."""
import asyncio
import json

import pytest

from a11y_agent import ROOT
from a11y_agent.fixer import HUMAN_ONLY, rule_edits
from a11y_agent.locator import _css_decl
from a11y_agent.models import Finding
from a11y_agent.perceiver import perceive
from a11y_agent.verifier import _port_open, layout_problems

CONFIG = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))


def _edit(rule, src):
    return rule_edits(Finding(id="f", rule=rule, source="reading", file="x.css", line=1), src)


def test_justified_text_becomes_start():
    e = _edit("text-justified", ".notice { text-align: justify; line-height: 1.1; }")
    assert e[0].old == "text-align: justify" and e[0].new == "text-align: start"


def test_tight_line_height_becomes_1_5():
    e = _edit("line-height-tight", ".notice { text-align: justify; line-height: 1.1; }")
    assert e[0].old == "line-height: 1.1" and e[0].new == "line-height: 1.5"


def test_motion_is_left_to_a_human():
    assert isinstance(_edit("motion-ignores-reduce", ".ticker span { animation: defile 18s linear infinite; }"), str)
    assert "motion-ignores-reduce" in HUMAN_ONLY


def test_css_rule_found_by_class():
    file, line = _css_decl(ROOT / CONFIG["src_dir"], ["notice"], "text-align")
    assert file.endswith("index.css") and line > 0


def test_vertical_reflow_allowed_only_for_line_spacing():
    before = {"p": [{"src": "a.tsx:1", "tag": "div", "box": [10, 100, 200, 40]}]}
    after = {"p": [{"src": "a.tsx:1", "tag": "div", "box": [10, 118, 200, 40]}]}
    assert layout_problems(before, after)                              # moved down 18px: refused by default
    assert not layout_problems(before, after, vertical_reflow_ok=True)  # line spacing grew: expected
    sideways = {"p": [{"src": "a.tsx:1", "tag": "div", "box": [40, 118, 200, 40]}]}
    assert layout_problems(before, sideways, vertical_reflow_ok=True)   # a sideways move is never expected


@pytest.mark.skipif(not _port_open(4173), reason="demo app not served on :4173")
def test_planted_reading_barriers_are_detected():
    pages = {p["id"]: p for p in asyncio.run(perceive(CONFIG))["pages"]}
    rules = {r["rule"]: r for r in pages["inscription"]["reading_issues"]}
    assert {"motion-ignores-reduce", "text-justified", "line-height-tight"} <= rules.keys()
    assert rules["text-justified"]["classes"] == ["notice"]
