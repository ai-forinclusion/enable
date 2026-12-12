"""Guardrails are hard rules: each forbidden change below must be rejected, each safe one accepted."""
import pytest

from a11y_agent.guardrails import check

F = "demo-app/src/pages/X.tsx"
BASE = '''import { useState } from 'react'
export default function X() {
  const [v, setV] = useState('')
  return (
    <form>
      <div className="lbl">Nom</div>
      <input value={v} onChange={(e) => setV(e.target.value)} />
      <img src="/a.svg" />
      <div className="btn" onClick={() => setV('')}>Valider</div>
      <button type="button" onClick={() => setV('x')}>Effacer</button>
    </form>
  )
}
'''


def variant(old: str, new: str) -> str:
    assert old in BASE
    return BASE.replace(old, new, 1)


SAFE = [
    ("alt text", '<img src="/a.svg" />', '<img src="/a.svg" alt="Logo de l\'université" />'),
    ("label by id", '<div className="lbl">Nom</div>\n      <input value',
     '<div className="lbl" id="l1">Nom</div>\n      <input aria-labelledby="l1" value'),
    ("div to button", '<div className="btn" onClick={() => setV(\'\')}>Valider</div>',
     '<button type="button" className="btn" onClick={() => setV(\'\')}>Valider</button>'),
    ("tabIndex 0 literal", '<img src="/a.svg" />', '<img src="/a.svg" alt="" tabIndex={0} />'),
]

UNSAFE = [
    ("aria-hidden on focusable", '<button type="button" onClick', '<button type="button" aria-hidden="true" onClick', "aria-hidden on a focusable"),
    ("role none on interactive", '<button type="button" onClick', '<button type="button" role="none" onClick', "role=none"),
    ("tabIndex > 0", '<img src="/a.svg" />', '<img src="/a.svg" tabIndex={3} />', "tabIndex > 0"),
    ("removed element", '      <img src="/a.svg" />\n', '', "elements added or removed"),
    ("added element", '<img src="/a.svg" />', '<img src="/a.svg" /><label>x</label>', "elements added or removed"),
    ("visible text", '>Valider</div>', '>Envoyer</div>', "visible text changed"),
    ("handler", "onClick={() => setV('')}", "onClick={() => setV('reset')}", "event handlers changed"),
    ("import", "import { useState } from 'react'", "import { useState, useEffect } from 'react'", "imports changed"),
    ("logic", "const [v, setV] = useState('')", "const [v, setV] = useState('x')", "JS logic changed"),
    ("div to button without type", '<div className="btn" onClick={() => setV(\'\')}>Valider</div>',
     '<button className="btn" onClick={() => setV(\'\')}>Valider</button>', 'type="button"'),
    ("logic attribute", '<input value={v}', '<input value={v.trim()}', "carries logic"),
    ("syntax error", '<img src="/a.svg" />', '<img src="/a.svg" alt= />', "parse error"),
]


@pytest.mark.parametrize("name,old,new", SAFE)
def test_safe_changes_pass(name, old, new):
    r = check(F, BASE, variant(old, new))
    assert r["ok"], (name, r["problems"])


@pytest.mark.parametrize("name,old,new,expect", UNSAFE)
def test_unsafe_changes_rejected(name, old, new, expect):
    r = check(F, BASE, variant(old, new))
    assert not r["ok"] and any(expect in p for p in r["problems"]), (name, r["problems"])


def test_path_allowlist():
    assert not check("agent/a11y_agent/fixer.py", "a", "b")["ok"]
    assert not check("demo-app/src/../../.github/workflows/a11y.yml", "a", "b")["ok"]


def test_css_rules():
    css = ".hint { color: #b4bcc2; }\n.btn { outline: 2px solid; }\n"
    assert check("demo-app/src/index.css", css, css.replace("#b4bcc2", "#4a6572"))["ok"]
    assert not check("demo-app/src/index.css", css, css.replace("outline: 2px solid", "outline: none"))["ok"]
    assert not check("demo-app/src/index.css", css, css + ".x { display: none; }\n")["ok"]


def test_allowlist_comes_from_config(tmp_path):
    import json

    from a11y_agent import ROOT
    from a11y_agent.harness import _allowed_roots
    cfg = tmp_path / "a11y.config.json"
    cfg.write_text(json.dumps({"src_dir": "web/app"}), encoding="utf-8")
    assert _allowed_roots(cfg) == [(ROOT / "web/app").resolve()]
    for bad in ({"src_dir": "."}, {"src_dir": "../elsewhere"}, {}):
        cfg.write_text(json.dumps(bad), encoding="utf-8")
        with pytest.raises(RuntimeError):
            _allowed_roots(cfg)
