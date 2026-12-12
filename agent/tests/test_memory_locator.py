from a11y_agent import ROOT
from a11y_agent.locator import _fallback, _from_data_src
from a11y_agent.memory import RunState, contrast, nearest_compliant

SRC = ROOT / "demo-app" / "src"


def test_contrast_math():
    assert round(contrast("#000000", "#ffffff"), 1) == 21.0
    assert nearest_compliant("#b4bcc2", "#ffffff", ["#eeeeee", "#4a6572", "#0b4f6c"]) == "#4a6572"
    assert nearest_compliant("#b4bcc2", "#ffffff", ["#eeeeee"]) is None


def test_run_state_stops(tmp_path):
    s = RunState(tmp_path / "rs.json")
    s.record("f1", "diff1", "build failed: X")
    assert s.should_stop("f1") is None
    s.record("f1", "diff2", "build failed: X")
    assert s.should_stop("f1") in ("2 attempts used", "same error twice")


def test_locator_data_src_and_fallback():
    assert _from_data_src("src/pages/Inscription.tsx:21", SRC) == ("demo-app/src/pages/Inscription.tsx", 21)
    assert _from_data_src("src/pages/Nope.tsx:1", SRC) is None
    loc, how = _fallback('<div class="btn">Valider l\'inscription</div>', SRC)
    assert loc and loc[0].endswith("Inscription.tsx") and how == "found by text"
    loc, how = _fallback('<div class="lbl"></div>', SRC)
    assert loc is None and "ambiguous" in how


def test_fix_all_one_fixer_per_file(tmp_path, monkeypatch):
    import asyncio
    import json

    from a11y_agent import REPORTS, fixer
    from a11y_agent.locator import locate
    from a11y_agent.memory import RunState
    scan = json.loads((REPORTS / "scan.json").read_text(encoding="utf-8"))
    config = json.loads((ROOT / "a11y.config.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(fixer, "RunState", lambda: RunState(tmp_path / "rs.json"))
    started = []
    real = fixer.fix_file

    async def spy(file, fs, *a, **k):
        started.append(file)
        return await real(file, fs, *a, **k)
    monkeypatch.setattr(fixer, "fix_file", spy)
    fs = locate(scan, config)
    out = asyncio.run(fixer.fix_all(fs, use_llm=False))
    files = {f.file for f in fs if f.file}
    assert sorted(started) == sorted({o.file for o in out}) and len(started) == len(set(started)) == len(files) >= 4
    assert all(o.guardrails["final"]["ok"] for o in out if o.diff)


def test_fallback_finds_jsx_attribute_from_lowercased_dom(tmp_path, monkeypatch):
    from a11y_agent import locator
    monkeypatch.setattr(locator, "ROOT", tmp_path)
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "page.tsx").write_text('<form>\n  <input value={cin} inputMode="numeric" maxLength={8} />\n</form>\n', encoding="utf-8")
    loc, how = locator._fallback('<input inputmode="numeric" maxlength="8" value="" data-a11y-id="x">', tmp_path / "app")
    assert loc == ("app/page.tsx", 2) and how == "found by attribute inputmode"
