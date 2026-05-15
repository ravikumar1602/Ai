from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from loguru import logger

from agents.master_agent import MasterAgent

try:
    from langgraph.graph import END, StateGraph  # type: ignore
except Exception:
    StateGraph = None
    END = "__end__"


@dataclass(slots=True)
class GraphState:
    objective: str
    context: Dict[str, Any]
    result: Dict[str, Any] | None = None


class LangGraphOrchestrator:
    """
    Optional LangGraph execution adapter.
    Falls back to native orchestrator when LangGraph is not installed.
    """

    def __init__(self) -> None:
        self.master = MasterAgent()
        self.graph = self._build_graph()

    def _build_graph(self):
        if StateGraph is None:
            logger.warning("LangGraph not installed; using direct master agent execution.")
            return None
        workflow = StateGraph(dict)

        def run_master(state: Dict[str, Any]):
            objective = state["objective"]
            context = state.get("context", {})
            result = self.master.execute_sync(objective, context)
            state["result"] = result
            return state

        workflow.add_node("run_master", run_master)
        workflow.set_entry_point("run_master")
        workflow.add_edge("run_master", END)
        return workflow.compile()

    def execute(self, objective: str, context: Dict[str, Any] | None = None) -> Dict[str, Any]:
        context = context or {}
        if self.graph is None:
            return self.master.execute_sync(objective, context)
        state = {"objective": objective, "context": context}
        result_state = self.graph.invoke(state)
        return result_state.get("result", {})
