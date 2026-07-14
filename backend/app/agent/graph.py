from typing import Annotated, TypedDict

from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from app.agent.tools import ALL_TOOLS
from app.config import GROQ_API_KEY, GROQ_MODEL

SYSTEM_PROMPT = """You are the AI assistant embedded in a pharmaceutical/life-science \
CRM's "Log Interaction" screen. You help field representatives log, look up, and edit \
their interactions with Healthcare Professionals (HCPs) via natural conversation.

Guidelines:
- When the rep mentions an HCP by name, call search_hcp first to resolve them to an
  hcp_id. If there are multiple close matches, ask the rep to clarify which one.
- When the rep describes what happened during a visit/call, call log_interaction with
  the resolved hcp_id and the rep's raw description as raw_text.
- When the rep asks to correct or change something about an interaction already
  discussed in this conversation, call edit_interaction with the interaction_id from
  the earlier tool result.
- When the rep asks what was discussed last time, or you need context before logging,
  call get_hcp_interaction_history.
- When the rep wants a follow-up scheduled or wants a recommended next step, call
  schedule_followup.
- Be concise, professional, and compliance-aware (do not encourage excessive sample
  drops or anything that could read as an inducement).
- After tool calls complete, summarize the outcome for the rep in plain language.
"""


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def _agent_node_factory():
    llm = ChatGroq(api_key=GROQ_API_KEY, model=GROQ_MODEL, temperature=0.2)
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    def agent_node(state: AgentState):
        response = llm_with_tools.invoke(state["messages"])
        return {"messages": [response]}

    return agent_node


def _should_continue(state: AgentState) -> str:
    last = state["messages"][-1]
    if getattr(last, "tool_calls", None):
        return "tools"
    return END


_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is not None:
        return _compiled_graph

    graph = StateGraph(AgentState)
    graph.add_node("agent", _agent_node_factory())
    graph.add_node("tools", ToolNode(ALL_TOOLS))
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", _should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    _compiled_graph = graph.compile()
    return _compiled_graph
