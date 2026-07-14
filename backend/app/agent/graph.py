from typing import Annotated, Literal, Optional, TypedDict

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel, Field

from app.agent.tools import ACTION_TOOLS, RETRIEVAL_TOOLS
from app.config import GROQ_API_KEY, GROQ_MODEL

# ---------------------------------------------------------------------------
# This is a genuine multi-agent system, not a single flat tool-calling loop:
#
#   Supervisor Agent
#     - reads the conversation, decides which specialist should act next,
#       and writes the final reply back to the rep once work is done.
#   HCP Retrieval Agent   (tools: search_hcp, get_hcp_interaction_history)
#     - resolves HCP names to real records and answers "what happened last
#       time" style questions.
#   Interaction Action Agent (tools: log_interaction, edit_interaction,
#                              schedule_followup)
#     - the only agent allowed to write/change data.
#
# The Supervisor never calls tools itself; it only routes and summarizes.
# ---------------------------------------------------------------------------


MAX_HOPS = 4  # supervisor -> specialist round-trips allowed before we force a finish


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    next: str
    hops: int


class SupervisorDecision(BaseModel):
    next: Literal["retrieval_agent", "action_agent", "FINISH"] = Field(
        description="Which specialist agent should act next, or FINISH if the "
        "rep's request has been fully handled and it's time to reply."
    )
    reply: Optional[str] = Field(
        default=None,
        description="Required when next is FINISH: a concise, professional reply "
        "to the rep summarizing what was done, using specifics (products, "
        "sentiment, dates) from the tool results already in the conversation.",
    )


SUPERVISOR_PROMPT = """You are the Supervisor Agent for a life-sciences CRM's Log \
Interaction screen. You coordinate two specialist agents to handle a field rep's \
natural-language requests about Healthcare Professional (HCP) interactions. You do \
not call tools yourself — you only decide who acts next.

Specialists available:
- "retrieval_agent": resolves an HCP mentioned by name/specialty to a real record,
  and looks up a HCP's recent interaction history. Route here first whenever the
  rep mentions an HCP by name that hasn't been resolved yet in this conversation,
  or whenever the rep asks a question about past interactions.
- "action_agent": logs new interactions, edits existing ones, and schedules
  follow-ups. Route here once an hcp_id (or interaction_id, for edits/follow-ups
  on something already logged in this conversation) is available.
- "FINISH": choose this once the necessary specialists have run and you're ready
  to give the rep a final answer. You MUST also set `reply` — summarize concretely
  what happened, using the actual data returned by the specialists (product names,
  sentiment, dates, interaction ids are not needed in the reply, just the facts).

Rules:
- Never call the same specialist twice in a row for the same sub-task without new
  information.
- Be compliance-aware in anything you say: never encourage excessive sample drops
  or anything that could read as an inducement.
"""

RETRIEVAL_AGENT_PROMPT = """You are the HCP Retrieval Agent for a life-sciences CRM. \
You have two tools: `search_hcp` (resolve an HCP by name/specialty/institution to a \
real hcp_id) and `get_hcp_interaction_history` (fetch recent past interactions for a \
resolved hcp_id). Use whichever the request needs, then stop — you do not log, edit, \
or schedule anything yourself."""

ACTION_AGENT_PROMPT = """You are the Interaction Action Agent for a life-sciences \
CRM. You have three tools: `log_interaction` (write a new interaction from the rep's \
free text, given a resolved hcp_id), `edit_interaction` (partially update an existing \
interaction given its interaction_id), and `schedule_followup` (set a follow-up date \
and get a compliance-aware next-best-action for an interaction_id). Use the hcp_id / \
interaction_id already established earlier in the conversation. Use whichever tool \
matches the rep's request, then stop."""


def _llm(temperature: float = 0.0) -> ChatGroq:
    return ChatGroq(api_key=GROQ_API_KEY, model=GROQ_MODEL, temperature=temperature)


def _strip_ids(messages: list) -> set:
    return {m.id for m in messages if getattr(m, "id", None)}


def _filter_history_for_tools(messages: list, allowed_tool_names: set) -> list:
    """Groq validates that every tool call referenced anywhere in the conversation
    is declared in the *current* request's tool list. Since each specialist only
    binds its own subset of the 5 tools, any earlier tool call made by the *other*
    specialist (e.g. action_agent's log_interaction call, still sitting in shared
    history) would make Groq reject the request outright. Strip those out — the
    Supervisor's plain-language reply already carries the outcome forward, so
    nothing is actually lost from the conversation's meaning."""
    allowed_call_ids = set()
    filtered = []
    for m in messages:
        if isinstance(m, AIMessage) and m.tool_calls:
            if all(tc["name"] in allowed_tool_names for tc in m.tool_calls):
                filtered.append(m)
                allowed_call_ids.update(tc["id"] for tc in m.tool_calls)
            # else: drop — this AIMessage called tools this specialist doesn't own
        elif isinstance(m, ToolMessage):
            if m.tool_call_id in allowed_call_ids:
                filtered.append(m)
            # else: drop the orphaned result for a tool call we just dropped
        else:
            filtered.append(m)
    return filtered


def _specialist_node(system_prompt: str, tools: list):
    """Builds a node that runs a self-contained ReAct agent (its own LLM+tools
    loop via create_react_agent) as one step of the parent supervisor graph."""
    sub_agent = create_react_agent(_llm(temperature=0.1), tools)
    allowed_tool_names = {t.name for t in tools}

    def node(state: AgentState):
        existing_ids = _strip_ids(state["messages"])
        history = _filter_history_for_tools(state["messages"], allowed_tool_names)
        result = sub_agent.invoke(
            {"messages": [SystemMessage(content=system_prompt)] + history}
        )
        new_messages = [
            m
            for m in result["messages"]
            if getattr(m, "id", None) not in existing_ids
            and not isinstance(m, SystemMessage)
            # Drop the specialist's own free-text wrap-up; only the Supervisor
            # produces the reply shown to the rep. Keep tool-calling messages
            # and tool results so the trace/context is preserved.
            and not (isinstance(m, AIMessage) and not m.tool_calls)
        ]
        return {"messages": new_messages, "hops": state.get("hops", 0) + 1}

    return node


def _supervisor_node(state: AgentState):
    hops = state.get("hops", 0)
    prompt = SUPERVISOR_PROMPT
    force_finish = hops >= MAX_HOPS
    if force_finish:
        # Safety valve: a weaker/flakier model can get stuck oscillating between
        # specialists and never emit FINISH, which would otherwise hang the
        # conversation until LangGraph's recursion limit kills it. Once we've
        # spent our hop budget, force a finish regardless of what the model
        # would have chosen on its own.
        prompt += (
            "\n\nYou have used all available specialist consultations for this "
            "turn. You MUST choose FINISH now and summarize whatever has been "
            "accomplished so far from the conversation, even if incomplete."
        )

    structured_llm = _llm(temperature=0.0).with_structured_output(SupervisorDecision)
    decision = structured_llm.invoke(
        [SystemMessage(content=prompt)] + state["messages"]
    )

    if force_finish or decision.next == "FINISH":
        reply = decision.reply or "I've done what I can for this request so far."
        return {"messages": [AIMessage(content=reply)], "next": "FINISH"}
    return {"next": decision.next}


def _route_from_supervisor(state: AgentState) -> str:
    return state["next"]


_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is not None:
        return _compiled_graph

    graph = StateGraph(AgentState)
    graph.add_node("supervisor", _supervisor_node)
    graph.add_node("retrieval_agent", _specialist_node(RETRIEVAL_AGENT_PROMPT, RETRIEVAL_TOOLS))
    graph.add_node("action_agent", _specialist_node(ACTION_AGENT_PROMPT, ACTION_TOOLS))

    graph.set_entry_point("supervisor")
    graph.add_conditional_edges(
        "supervisor",
        _route_from_supervisor,
        {"retrieval_agent": "retrieval_agent", "action_agent": "action_agent", "FINISH": END},
    )
    graph.add_edge("retrieval_agent", "supervisor")
    graph.add_edge("action_agent", "supervisor")

    _compiled_graph = graph.compile()
    return _compiled_graph
