"""LangGraph engine: the orchestrator's states as a StateGraph. Same handlers, same order; edges only follow
what each handler returns, so still no LLM decides the flow. `python -m a11y_agent.orchestrator --engine langgraph`."""
from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .orchestrator import Run, S


class GraphState(TypedDict):
    next: str


def build_graph(run: Run):
    g = StateGraph(GraphState)
    states = list(run.handlers())
    for s in states:
        g.add_node(s.value, lambda _st, s=s: {"next": run.step(s).value})
        g.add_conditional_edges(s.value, lambda st: st["next"], {**{x.value: x.value for x in states}, S.DONE.value: END, S.FAILED.value: END})
    g.add_edge(START, S.BUILD.value)
    return g.compile()


def run_graph(run: Run) -> S:
    try:
        out = build_graph(run).invoke({"next": S.BUILD.value}, {"recursion_limit": 50})
        return S(out["next"])
    finally:
        if run.preview:
            run.preview.terminate()
