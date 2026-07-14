from collections import defaultdict

from fastapi import APIRouter
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from app.agent.graph import SYSTEM_PROMPT, get_graph
from app.schemas import ChatRequest, ChatResponse, ToolCallTrace

router = APIRouter(prefix="/chat", tags=["chat"])

# In-memory per-thread conversation history. Fine for an assignment/demo; a real
# deployment would use LangGraph's persistent checkpointing instead.
_threads: dict[str, list] = defaultdict(list)


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    history = _threads[payload.thread_id]
    if not history:
        history.append(SystemMessage(content=SYSTEM_PROMPT))
    history.append(HumanMessage(content=payload.message))
    input_len = len(history)

    graph = get_graph()
    result = graph.invoke({"messages": history}, config={"recursion_limit": 25})
    new_messages = result["messages"]
    _threads[payload.thread_id] = new_messages

    generated = new_messages[input_len:]

    tool_call_meta: dict[str, dict] = {}
    trace: list[ToolCallTrace] = []
    for msg in generated:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_call_meta[tc["id"]] = {"tool": tc["name"], "args": tc["args"]}
        if isinstance(msg, ToolMessage):
            meta = tool_call_meta.get(msg.tool_call_id)
            if meta:
                trace.append(
                    ToolCallTrace(
                        tool=meta["tool"], args=meta["args"], result=str(msg.content)
                    )
                )

    final_reply = ""
    for msg in reversed(generated):
        if isinstance(msg, AIMessage) and msg.content:
            final_reply = msg.content
            break

    return ChatResponse(reply=final_reply, tool_calls=trace)


@router.delete("/{thread_id}")
def reset_thread(thread_id: str) -> dict:
    _threads.pop(thread_id, None)
    return {"status": "cleared"}
