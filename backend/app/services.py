from datetime import date, datetime
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import DEFAULT_REP_NAME
from app.llm import extract_interaction_fields, suggest_next_best_action
from app.models import HCP, Channel, Interaction, Sentiment


class NotFoundError(Exception):
    pass


def search_hcp(db: Session, query: str, limit: int = 5) -> list[HCP]:
    like = f"%{query.strip()}%"
    return (
        db.query(HCP)
        .filter(
            or_(
                HCP.name.ilike(like),
                HCP.specialty.ilike(like),
                HCP.institution.ilike(like),
            )
        )
        .limit(limit)
        .all()
    )


def get_hcp(db: Session, hcp_id: str) -> HCP:
    hcp = db.get(HCP, hcp_id)
    if not hcp:
        raise NotFoundError(f"No HCP found with id {hcp_id}")
    return hcp


def get_hcp_history(db: Session, hcp_id: str, limit: int = 5) -> list[Interaction]:
    return (
        db.query(Interaction)
        .filter(Interaction.hcp_id == hcp_id)
        .order_by(Interaction.interaction_date.desc(), Interaction.created_at.desc())
        .limit(limit)
        .all()
    )


def create_interaction_structured(db: Session, data: dict) -> Interaction:
    hcp = get_hcp(db, data["hcp_id"])
    interaction = Interaction(
        hcp_id=hcp.id,
        rep_name=data.get("rep_name") or DEFAULT_REP_NAME,
        interaction_date=data.get("interaction_date") or date.today(),
        channel=data.get("channel") or Channel.visit,
        topics_discussed=data.get("topics_discussed"),
        products_discussed=data.get("products_discussed") or [],
        samples_dropped=data.get("samples_dropped") or [],
        materials_shared=data.get("materials_shared") or [],
        sentiment=data.get("sentiment") or Sentiment.neutral,
        summary=data.get("summary"),
        next_best_action=data.get("next_best_action"),
        follow_up_date=data.get("follow_up_date"),
        raw_notes=data.get("raw_notes"),
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def log_interaction_from_text(
    db: Session,
    hcp_id: str,
    raw_text: str,
    rep_name: Optional[str] = None,
    interaction_date: Optional[date] = None,
) -> Interaction:
    """Used by the `log_interaction` LangGraph tool: takes free text, runs LLM
    extraction, and writes an interaction row."""
    hcp = get_hcp(db, hcp_id)
    fields = extract_interaction_fields(raw_text)

    channel = fields.get("channel") or "visit"
    if channel not in Channel.__members__:
        channel = "visit"
    sentiment = fields.get("sentiment") or "neutral"
    if sentiment not in Sentiment.__members__:
        sentiment = "neutral"

    interaction = Interaction(
        hcp_id=hcp.id,
        rep_name=rep_name or DEFAULT_REP_NAME,
        interaction_date=interaction_date or date.today(),
        channel=Channel(channel),
        topics_discussed=fields.get("topics_discussed"),
        products_discussed=fields.get("products_discussed") or [],
        samples_dropped=fields.get("samples_dropped") or [],
        materials_shared=fields.get("materials_shared") or [],
        sentiment=Sentiment(sentiment),
        summary=fields.get("summary"),
        next_best_action=fields.get("next_best_action"),
        raw_notes=raw_text,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def update_interaction(db: Session, interaction_id: str, changes: dict) -> Interaction:
    interaction = db.get(Interaction, interaction_id)
    if not interaction:
        raise NotFoundError(f"No interaction found with id {interaction_id}")

    for field, value in changes.items():
        if value is None:
            continue
        if field == "channel" and not isinstance(value, Channel):
            value = Channel(value)
        if field == "sentiment" and not isinstance(value, Sentiment):
            value = Sentiment(value)
        setattr(interaction, field, value)

    interaction.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(interaction)
    return interaction


def schedule_followup(
    db: Session,
    interaction_id: str,
    follow_up_date: Optional[date] = None,
    suggest_action: bool = True,
) -> Interaction:
    interaction = db.get(Interaction, interaction_id)
    if not interaction:
        raise NotFoundError(f"No interaction found with id {interaction_id}")

    if follow_up_date:
        interaction.follow_up_date = follow_up_date

    if suggest_action:
        history = get_hcp_history(db, interaction.hcp_id, limit=5)
        history_text = "\n".join(
            f"- {h.interaction_date}: {h.summary or h.topics_discussed}"
            for h in history
            if h.id != interaction.id
        )
        interaction.next_best_action = suggest_next_best_action(
            interaction.summary or interaction.topics_discussed or "", history_text
        )

    interaction.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(interaction)
    return interaction


def list_interactions(db: Session, hcp_id: Optional[str] = None) -> list[Interaction]:
    q = db.query(Interaction)
    if hcp_id:
        q = q.filter(Interaction.hcp_id == hcp_id)
    return q.order_by(Interaction.interaction_date.desc(), Interaction.created_at.desc()).all()


def get_interaction(db: Session, interaction_id: str) -> Interaction:
    interaction = db.get(Interaction, interaction_id)
    if not interaction:
        raise NotFoundError(f"No interaction found with id {interaction_id}")
    return interaction
