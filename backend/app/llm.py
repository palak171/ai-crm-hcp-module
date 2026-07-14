import json

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.config import GROQ_API_KEY, GROQ_MODEL

_llm = None


def get_llm(temperature: float = 0.0) -> ChatGroq:
    global _llm
    if _llm is None or _llm.temperature != temperature:
        _llm = ChatGroq(
            api_key=GROQ_API_KEY, model=GROQ_MODEL, temperature=temperature
        )
    return _llm


EXTRACTION_SYSTEM_PROMPT = """You are a life-sciences CRM assistant that turns a field \
representative's free-text notes about a Healthcare Professional (HCP) interaction into \
structured data. Read the notes and respond with ONLY a JSON object (no markdown fences, \
no commentary) with these exact keys:

- "channel": one of "visit", "call", "email", "conference", "virtual_meeting" (best guess, default "visit")
- "topics_discussed": short free-text summary of what was discussed
- "products_discussed": array of product/drug names mentioned (strings)
- "samples_dropped": array of strings like "Product X x2" for any samples left
- "materials_shared": array of strings for any brochures/materials/leave-behinds mentioned
- "sentiment": one of "positive", "neutral", "negative" reflecting the HCP's reaction
- "summary": one concise professional paragraph (2-3 sentences) summarizing the interaction
- "next_best_action": a short recommended next step for the rep, or null

Only use information present in the notes. Do not invent products or numbers that are not mentioned.
"""


def extract_interaction_fields(raw_text: str) -> dict:
    llm = get_llm(temperature=0.0)
    messages = [
        SystemMessage(content=EXTRACTION_SYSTEM_PROMPT),
        HumanMessage(content=raw_text),
    ]
    response = llm.invoke(messages)
    content = response.content.strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.startswith("json"):
            content = content[4:]
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {
            "channel": "visit",
            "topics_discussed": raw_text,
            "products_discussed": [],
            "samples_dropped": [],
            "materials_shared": [],
            "sentiment": "neutral",
            "summary": raw_text[:400],
            "next_best_action": None,
        }


NEXT_BEST_ACTION_PROMPT = """You are a compliance-aware life-sciences CRM assistant. Given a \
summary of a rep's interaction with a Healthcare Professional (HCP) and their recent interaction \
history, suggest ONE concise next-best-action for the rep (one sentence). Be compliance-aware: do \
not suggest another sample drop if samples were already dropped recently, and do not suggest \
anything that sounds like an inducement. Respond with plain text only, no preamble.
"""


def suggest_next_best_action(interaction_summary: str, recent_history: str) -> str:
    llm = get_llm(temperature=0.3)
    messages = [
        SystemMessage(content=NEXT_BEST_ACTION_PROMPT),
        HumanMessage(
            content=f"Latest interaction summary:\n{interaction_summary}\n\n"
            f"Recent history:\n{recent_history or '(no prior interactions)'}"
        ),
    ]
    response = llm.invoke(messages)
    return response.content.strip()
