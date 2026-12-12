"""The LangGraph engine runs the same handlers, in the same order, as the native state machine."""
import re
from pathlib import Path

import pytest

from a11y_agent import graph

pytest.importorskip("langgraph")


def test_edges_match_the_orchestrator_source():
    src = (Path(graph.__file__).parent / "orchestrator.py").read_text(encoding="utf-8")
    found: dict[str, set[str]] = {}
    current = None
    for line in src.splitlines():
        m = re.match(r"    def (build|perceive|walk|audit|locate|fix|verify|retry|report)\(self\)", line)
        if m:
            current = m.group(1).upper()
        elif re.match(r"    def ", line):
            current = None
        r = re.search(r"return S\.([A-Z]+)", line)
        if current and r:
            found.setdefault(current, set()).add(r.group(1))
    assert found == {k: set(v) for k, v in graph.EDGES.items()}


class FakeRun:
    """Plays a scripted path: LOCATE -> FIX -> VERIFY -> RETRY -> FIX -> VERIFY -> RETRY -> REPORT."""

    def __init__(self, stop_after="REPORT"):
        from a11y_agent.orchestrator import S
        self.S, self.calls, self.ctx, self.preview, self.retries = S, [], {"timings": {}}, None, 0
        self.stop_after = S(stop_after)

    def _h(self, name, nxt):
        self.calls.append(name)
        return self.S(nxt)

    def build(self): return self._h("BUILD", "PERCEIVE")
    def perceive(self): return self._h("PERCEIVE", "WALK")
    def walk(self): return self._h("WALK", "AUDIT")
    def audit(self): return self._h("AUDIT", "LOCATE")
    def locate(self): return self._h("LOCATE", "FIX")
    def fix(self): return self._h("FIX", "VERIFY")
    def verify(self): return self._h("VERIFY", "RETRY")

    def retry(self):
        self.retries += 1
        return self._h("RETRY", "FIX" if self.retries == 1 else "REPORT")

    def report(self): return self._h("REPORT", "DONE")


def native(run):
    from a11y_agent.orchestrator import Run
    return Run.run(run)   # the native loop, on the same fake handlers


def test_same_path_as_native_engine():
    a, b = FakeRun(), FakeRun()
    assert graph.run_graph(a).value == native(b).value == "DONE"
    assert a.calls == b.calls
    assert a.calls.count("FIX") == 2 and a.calls[-1] == "REPORT"


def test_until_stops_both_engines_at_the_same_state():
    a, b = FakeRun("LOCATE"), FakeRun("LOCATE")
    assert graph.run_graph(a).value == native(b).value == "DONE"
    assert a.calls == b.calls == ["BUILD", "PERCEIVE", "WALK", "AUDIT", "LOCATE"]


def test_build_failure_ends_the_graph():
    a = FakeRun()
    a.build = lambda: a._h("BUILD", "FAILED")
    assert graph.run_graph(a).value == "FAILED" and a.calls == ["BUILD"]


def test_mermaid_lists_every_edge():
    m = graph.mermaid()
    assert m.count("-->") == 1 + sum(len(v) for v in graph.EDGES.values())
