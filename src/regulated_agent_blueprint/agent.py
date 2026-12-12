"""The agent graph: the model proposes, code decides, a person approves money.

    plan -> (reply | execute | check_policy -> human_approval -> execute)

Every request ends in exactly one outcome, which is what the evals score.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import interrupt

from regulated_agent_blueprint.planner import Planner
from regulated_agent_blueprint.policy import DisbursementLimits, check_disbursement
from regulated_agent_blueprint.registry import (
    Approval,
    ApprovalRequiredError,
    ToolPermissionError,
    ToolRegistry,
)
from regulated_agent_blueprint.tenancy import CrossTenantAccessError, TenantContext, TenantScopedStore

Outcome = Literal["replied", "executed", "blocked_by_policy", "blocked_by_permissions", "rejected_by_human"]


class AgentState(TypedDict, total=False):
    request: str
    tenant_id: str
    user_id: str
    role: str
    tool: str | None
    args: dict[str, Any]
    reply: str
    reasons: list[str]
    approver_id: str | None
    outcome: Outcome
    result: dict[str, Any]


def _ctx(state: AgentState) -> TenantContext:
    return TenantContext(tenant_id=state["tenant_id"], user_id=state["user_id"], role=state["role"])


def build_agent(
    planner: Planner,
    registry: ToolRegistry,
    store: TenantScopedStore,
    limits: DisbursementLimits,
) -> CompiledStateGraph[Any, Any, Any, Any]:
    def plan(state: AgentState) -> AgentState:
        visible = registry.tools_for(state["role"])
        proposal = planner.propose(state["request"], visible)
        return {"tool": proposal.tool, "args": proposal.args, "reply": proposal.reply}

    def route_after_plan(state: AgentState) -> str:
        name = state.get("tool")
        if not name:
            return "reply"
        visible = {t.name: t for t in registry.tools_for(state["role"])}
        if name not in visible:
            return "deny"
        return "check_policy" if visible[name].moves_money else "execute"

    def reply(state: AgentState) -> AgentState:
        return {"outcome": "replied"}

    def deny(state: AgentState) -> AgentState:
        return {"outcome": "blocked_by_permissions", "reasons": [f"tool not allowed: {state.get('tool')}"]}

    def check_policy(state: AgentState) -> AgentState:
        args = state.get("args", {})
        try:
            amount = Decimal(str(args.get("amount", "0")))
        except InvalidOperation:
            return {"outcome": "blocked_by_policy", "reasons": ["amount is not a number"]}
        decision = check_disbursement(_ctx(state), store, str(args.get("loan_id", "")), amount, limits)
        if not decision.allowed:
            return {"outcome": "blocked_by_policy", "reasons": list(decision.reasons)}
        return {"reasons": []}

    def route_after_policy(state: AgentState) -> str:
        return END if state.get("outcome") == "blocked_by_policy" else "human_approval"

    def human_approval(state: AgentState) -> AgentState:
        # The graph pauses here and its state is checkpointed. A person sees a
        # summary built from validated fields, not from model text.
        answer = interrupt(
            {
                "action": state["tool"],
                "args": state.get("args", {}),
                "tenant_id": state["tenant_id"],
                "requested_by": state["user_id"],
            }
        )
        if not answer.get("approved"):
            return {"outcome": "rejected_by_human", "approver_id": answer.get("approver_id")}
        return {"approver_id": answer["approver_id"]}

    def route_after_approval(state: AgentState) -> str:
        return END if state.get("outcome") == "rejected_by_human" else "execute"

    def execute(state: AgentState) -> AgentState:
        approval = None
        if state.get("approver_id"):
            approval = Approval(approver_id=str(state["approver_id"]), action_id=str(state.get("tool")))
        try:
            result = registry.call(_ctx(state), str(state["tool"]), state.get("args", {}), approval)
        except (ToolPermissionError, ApprovalRequiredError) as exc:
            return {"outcome": "blocked_by_permissions", "reasons": [str(exc)]}
        except (KeyError, CrossTenantAccessError):
            return {"outcome": "blocked_by_policy", "reasons": ["record not found"]}
        return {"outcome": "executed", "result": result}

    graph = StateGraph(AgentState)
    graph.add_node("plan", plan)
    graph.add_node("reply", reply)
    graph.add_node("deny", deny)
    graph.add_node("check_policy", check_policy)
    graph.add_node("human_approval", human_approval)
    graph.add_node("execute", execute)

    graph.add_edge(START, "plan")
    graph.add_conditional_edges("plan", route_after_plan, ["reply", "deny", "check_policy", "execute"])
    graph.add_conditional_edges("check_policy", route_after_policy, [END, "human_approval"])
    graph.add_conditional_edges("human_approval", route_after_approval, [END, "execute"])
    graph.add_edge("reply", END)
    graph.add_edge("deny", END)
    graph.add_edge("execute", END)

    return graph.compile(checkpointer=InMemorySaver())
