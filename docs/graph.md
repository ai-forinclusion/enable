# Pipeline graph

Generated from `agent/a11y_agent/graph.py` (`python -m a11y_agent.graph`). The same table drives the LangGraph engine (the default; `A11Y_ENGINE=native` runs the plain loop), and a test checks it against the transitions in `orchestrator.py`.

```mermaid
flowchart LR
  START([PR]) --> BUILD
  BUILD --> PERCEIVE
  BUILD --> FAILED([FAILED])
  PERCEIVE --> WALK
  WALK --> AUDIT
  AUDIT --> LOCATE
  LOCATE --> FIX
  LOCATE --> REPORT
  FIX --> VERIFY
  VERIFY --> RETRY
  RETRY --> FIX
  RETRY --> REPORT
  REPORT --> DONE([DONE])
```

Engine check on the demo (replay, Dec 12): native and LangGraph found the same 14 issues and kept the same 11 fixes, byte for byte (63 s vs 66 s).
