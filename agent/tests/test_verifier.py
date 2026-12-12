"""The verifier must keep the good fix and drop each bad one with its exact reason.
Bad fixes here all PASS the guardrails on purpose: only building, rescanning and measuring catch them."""
import asyncio
import json

import pytest

from a11y_agent import REPORTS, ROOT
from a11y_agent.fixer import apply_edits, unified
from a11y_agent.locator import locate
from a11y_agent.memory import RunState
from a11y_agent.models import Edit
from a11y_agent.verifier import Unit, Verifier

CONFIG = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))


def unit(file, fid, old, new, line):
    text = (ROOT / file).read_text(encoding="utf-8")
    e = Edit(finding_id=fid, line=line, old=old, new=new, why="test")
    after, errs = apply_edits(text, [e])
    assert not errs, errs
    return Unit(file, [fid], [e], unified(file, text, after), "test")


@pytest.fixture(scope="module")
def outcome(tmp_path_factory):
    scan = json.loads((REPORTS / "scan.json").read_text(encoding="utf-8"))
    fs = locate(scan, CONFIG)
    by = {(f.rule, (f.file or "").rsplit("/", 1)[-1]): f for f in fs}
    css, insc, fact = "demo-app/src/index.css", "demo-app/src/pages/Inscription.tsx", "demo-app/src/pages/Facture.tsx"
    contrast = by[("color-contrast", "index.css")]
    units = [
        unit(css, contrast.id, "color: #b4bcc2;", "color: #4a6572;", contrast.line),                               # good
        unit(css, "layout-break", "font-size: 13px; color: #b4bcc2;", "font-size: 22px; color: #b4bcc2;", contrast.line),  # moves things
        unit(insc, "build-break", 'inputMode="numeric"', 'inputMode="chiffres"', 33),                              # TS type error
        unit(fact, by[("image-alt", "Facture.tsx")].id, "<h1>", '<h1 title="facture">', 23),                      # fixes nothing
    ]
    # the bad ones conflict on the same CSS line with the good one only when combined: isolate them
    v = Verifier(CONFIG, fs, scan, port=4175)
    res = asyncio.run(v.run(units, RunState(tmp_path_factory.mktemp("s") / "rs.json")))
    return {u["finding_ids"][0]: u for u in res["units"]}, res, contrast.id


def test_good_fix_kept(outcome):
    units, res, cid = outcome
    assert units[cid]["status"] == "kept"
    assert units[cid]["checks"]["violation_gone"][cid] is True
    assert "#4a6572" in res["patch"]


def test_layout_change_dropped(outcome):
    u = outcome[0]["layout-break"]
    assert u["status"] == "dropped" and ("layout" in u["error"] or "moved" in u["error"])


def test_build_error_dropped_with_exact_error(outcome):
    u = outcome[0]["build-break"]
    assert u["status"] == "dropped" and "build failed" in u["error"] and "chiffres" in u["error"]


def test_no_effect_fix_dropped(outcome):
    units = outcome[0]
    u = next(x for k, x in units.items() if k.startswith("image-alt"))
    assert u["status"] == "dropped" and "still present" in u["error"]
