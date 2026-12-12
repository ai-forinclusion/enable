"""The same pipeline as a LangGraph StateGraph (optional engine: A11Y_ENGINE=langgraph, `pip install langgraph`).

Nothing new decides the flow: every node calls the orchestrator's own state handler, and the handler's return value
picks the edge. So both engines run the same code in the same order; LangGraph adds the graph runtime and its diagram.
The default engine stays orchestrator.Run.run() (no extra dependency in the client's CI).
"""
from __future__ import annotations

import time
from collections.abc import Hashable
from typing import Any, TypedDict

from .harness import Log

log = Log("graph")

# Every transition a handler can return, read from orchestrator.py (a test checks this table against the source).
EDGES: dict[str, list[str]] = {
    "BUILD": ["PERCEIVE", "FAILED"],
    "PERCEIVE": ["WALK"],
    "WALK": ["AUDIT"],
    "AUDIT": ["LOCATE"],
    "LOCATE": ["FIX", "REPORT"],
    "FIX": ["VERIFY"],
    "VERIFY": ["RETRY"],
    "RETRY": ["FIX", "REPORT"],
    "REPORT": ["DONE"],
}
END_STATES = ("DONE", "FAILED")


class State(TypedDict):
    next: str        # the state the last handler chose; the run's data stays in Run.ctx (not serializable: Finding objects, servers)


def build_graph(run: Any) -> Any:
    from langgraph.graph import END, START, StateGraph

    from .orchestrator import S

    handlers = {"BUILD": run.build, "PERCEIVE": run.perceive, "WALK": run.walk, "AUDIT": run.audit, "LOCATE": run.locate,
                "FIX": run.fix, "VERIFY": run.verify, "RETRY": run.retry, "REPORT": run.report}

    def node(name: str):
        def step(_: State) -> State:
            t0 = time.time()
            log("enter", state=name)
            nxt = handlers[name]()
            run.ctx["timings"][name] = round(run.ctx["timings"].get(name, 0) + time.time() - t0, 2)
            log("exit", state=name, next=nxt.value, seconds=run.ctx["timings"][name])
            if name == run.stop_after.value and nxt != S.FAILED:   # --until: stop after this state
                return {"next": "DONE"}
            assert nxt.value in EDGES[name] or nxt.value in END_STATES, f"{name} -> {nxt.value} is not in EDGES"
            return {"next": nxt.value}
        return step

    g = StateGraph(State)
    for name in EDGES:
        g.add_node(name, node(name))
    g.add_edge(START, "BUILD")
    for name, targets in EDGES.items():
        routes: dict[Hashable, str] = {t: (END if t in END_STATES else t) for t in targets}
        routes["DONE"] = END                                      # --until can end the run after any state
        g.add_conditional_edges(name, lambda s: s["next"], routes)
    return g.compile()


def run_graph(run: Any) -> Any:
    from .orchestrator import S
    try:
        out = build_graph(run).invoke({"next": "BUILD"}, {"recursion_limit": 40})
        return S(out["next"])
    finally:
        if run.preview:
            run.preview.terminate()


def mermaid() -> str:
    """The graph as Mermaid, drawn from EDGES (same table the engine runs)."""
    lines = ["flowchart LR", "  START([PR]) --> BUILD"]
    for a, targets in EDGES.items():
        for b in targets:
            lines.append(f"  {a} --> {b}" if b not in END_STATES else f"  {a} --> {b}([{b}])")
    return "\n".join(lines)


if __name__ == "__main__":
    print(mermaid())
