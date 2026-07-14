import json
from datetime import date, datetime
from typing import Optional

from langchain_core.tools import tool

from app import services
from app.db import SessionLocal
from app.models import Sentiment


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


@tool
def search_hcp(query: str) -> str:
    """Search for a Healthcare Professional (HCP) by name, specialty, or institution.
    Use this first whenever the rep mentions an HCP by name, to resolve them to an
    hcp_id before logging or looking up interactions. Returns a JSON list of matches
    with id, name, specialty, and institution."""
    db = SessionLocal()
    try:
        matches = services.search_hcp(db, query)
        if not matches:
            return f"No HCPs found matching '{query}'."
        return json.dumps(
            [
                {
                    "id": h.id,
                    "name": h.name,
                    "specialty": h.specialty,
                    "institution": h.institution,
                }
                for h in matches
            ]
        )
    finally:
        db.close()


@tool
def log_interaction(hcp_id: str, raw_text: str, interaction_date: Optional[str] = None) -> str:
    """Log a new HCP interaction. `hcp_id` must be a real HCP id (use search_hcp first
    to resolve the HCP's name to an id). `raw_text` is the rep's free-text description
    of what happened (who they saw, what was discussed, products/samples mentioned,
    how the HCP reacted). This tool uses an LLM to extract structured fields
    (channel, topics, products, samples, sentiment) and a short summary from the text,
    then saves the interaction. `interaction_date` is optional, format YYYY-MM-DD,
    defaults to today. Returns a confirmation including the new interaction_id."""
    db = SessionLocal()
    try:
        interaction = services.log_interaction_from_text(
            db,
            hcp_id=hcp_id,
            raw_text=raw_text,
            interaction_date=_parse_date(interaction_date),
        )
        return (
            f"Interaction logged successfully (interaction_id: {interaction.id}).\n"
            f"Channel: {interaction.channel.value}\n"
            f"Summary: {interaction.summary}\n"
            f"Products discussed: {interaction.products_discussed}\n"
            f"Samples dropped: {interaction.samples_dropped}\n"
            f"Sentiment: {interaction.sentiment.value}"
        )
    except services.NotFoundError as e:
        return f"Error: {e}"
    finally:
        db.close()


@tool
def edit_interaction(
    interaction_id: str,
    topics_discussed: Optional[str] = None,
    products_discussed: Optional[list[str]] = None,
    samples_dropped: Optional[list[str]] = None,
    materials_shared: Optional[list[str]] = None,
    sentiment: Optional[str] = None,
    next_best_action: Optional[str] = None,
    follow_up_date: Optional[str] = None,
) -> str:
    """Edit/correct a previously logged interaction. Only pass the fields that need to
    change; omit everything else. `sentiment` must be one of positive/neutral/negative.
    `follow_up_date` format YYYY-MM-DD. Use this when the rep says something like
    "actually change..." or "update the interaction with Dr. X..."."""
    db = SessionLocal()
    try:
        changes = {
            "topics_discussed": topics_discussed,
            "products_discussed": products_discussed,
            "samples_dropped": samples_dropped,
            "materials_shared": materials_shared,
            "next_best_action": next_best_action,
            "follow_up_date": _parse_date(follow_up_date),
        }
        if sentiment:
            if sentiment not in Sentiment.__members__:
                return f"Error: sentiment must be one of {list(Sentiment.__members__)}"
            changes["sentiment"] = sentiment

        interaction = services.update_interaction(db, interaction_id, changes)
        return (
            f"Interaction {interaction.id} updated successfully.\n"
            f"Topics: {interaction.topics_discussed}\n"
            f"Products discussed: {interaction.products_discussed}\n"
            f"Samples dropped: {interaction.samples_dropped}\n"
            f"Sentiment: {interaction.sentiment.value}\n"
            f"Follow-up date: {interaction.follow_up_date}"
        )
    except services.NotFoundError as e:
        return f"Error: {e}"
    finally:
        db.close()


@tool
def get_hcp_interaction_history(hcp_id: str, limit: int = 5) -> str:
    """Get the most recent past interactions logged for a given HCP (by hcp_id).
    Use this to give context-aware answers, e.g. "what did we discuss last time",
    or to avoid recommending another sample drop if one was already given recently."""
    db = SessionLocal()
    try:
        history = services.get_hcp_history(db, hcp_id, limit=limit)
        if not history:
            return "No prior interactions found for this HCP."
        lines = []
        for h in history:
            lines.append(
                f"- {h.interaction_date} ({h.channel.value}): {h.summary or h.topics_discussed} "
                f"[sentiment: {h.sentiment.value}, samples: {h.samples_dropped}, id: {h.id}]"
            )
        return "\n".join(lines)
    finally:
        db.close()


@tool
def schedule_followup(interaction_id: str, follow_up_date: Optional[str] = None) -> str:
    """Set a follow-up date on a logged interaction and get an AI-suggested,
    compliance-aware next-best-action for the rep (won't suggest another sample drop
    if one was recently given). `follow_up_date` format YYYY-MM-DD; if omitted, only
    the suggested next action is generated."""
    db = SessionLocal()
    try:
        interaction = services.schedule_followup(
            db, interaction_id, follow_up_date=_parse_date(follow_up_date)
        )
        return (
            f"Follow-up updated for interaction {interaction.id}.\n"
            f"Follow-up date: {interaction.follow_up_date}\n"
            f"Suggested next best action: {interaction.next_best_action}"
        )
    except services.NotFoundError as e:
        return f"Error: {e}"
    finally:
        db.close()


RETRIEVAL_TOOLS = [
    search_hcp,
    get_hcp_interaction_history,
]

ACTION_TOOLS = [
    log_interaction,
    edit_interaction,
    schedule_followup,
]

ALL_TOOLS = RETRIEVAL_TOOLS + ACTION_TOOLS
