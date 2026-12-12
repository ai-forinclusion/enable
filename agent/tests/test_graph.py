import pytest

pytest.importorskip("langgraph")
from a11y_agent.graph import build_graph  # noqa: E402
from a11y_agent.orchestrator import S  # noqa: E402


class FakeRun:
    """Walks BUILD..REPORT with one RETRY → FIX loop, like a real run where the verifier dropped a fix."""
    preview = None

    def __init__(self, stop_after=S.REPORT):
        self.stop_after, self.seen, self.retried = stop_after, [], False

    def handlers(self):
        return {s: None for s in (S.BUILD, S.PERCEIVE, S.WALK, S.AUDIT, S.LOCATE, S.FIX, S.VERIFY, S.RETRY, S.REPORT)}

    def step(self, s):
        self.seen.append(s)
        order = {S.BUILD: S.PERCEIVE, S.PERCEIVE: S.WALK, S.WALK: S.AUDIT, S.AUDIT: S.LOCATE, S.LOCATE: S.FIX,
                 S.FIX: S.VERIFY, S.VERIFY: S.RETRY, S.REPORT: S.DONE}
        if s == S.RETRY:
            nxt, self.retried = (S.REPORT if self.retried else S.FIX), True
        else:
            nxt = order[s]
        return S.DONE if s == self.stop_after else nxt


def test_graph_follows_handler_returns_including_retry():
    run = FakeRun()
    out = build_graph(run).invoke({"next": "BUILD"})
    assert out["next"] == "DONE"
    assert [s.value for s in run.seen] == ["BUILD", "PERCEIVE", "WALK", "AUDIT", "LOCATE", "FIX", "VERIFY", "RETRY",
                                           "FIX", "VERIFY", "RETRY", "REPORT"]


def test_graph_stops_after():
    run = FakeRun(stop_after=S.LOCATE)
    assert build_graph(run).invoke({"next": "BUILD"})["next"] == "DONE"
    assert run.seen[-1] == S.LOCATE
