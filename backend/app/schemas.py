from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models import Channel, Sentiment


class HCPOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    specialty: str
    institution: str
    city: str
    email: Optional[str] = None
    phone: Optional[str] = None
    preferred_channel: Channel


class InteractionCreate(BaseModel):
    hcp_id: str
    rep_name: Optional[str] = None
    interaction_date: date
    channel: Channel = Channel.visit
    topics_discussed: Optional[str] = None
    products_discussed: list[str] = []
    samples_dropped: list[str] = []
    materials_shared: list[str] = []
    sentiment: Sentiment = Sentiment.neutral
    next_best_action: Optional[str] = None
    follow_up_date: Optional[date] = None
    raw_notes: Optional[str] = None


class InteractionUpdate(BaseModel):
    interaction_date: Optional[date] = None
    channel: Optional[Channel] = None
    topics_discussed: Optional[str] = None
    products_discussed: Optional[list[str]] = None
    samples_dropped: Optional[list[str]] = None
    materials_shared: Optional[list[str]] = None
    sentiment: Optional[Sentiment] = None
    summary: Optional[str] = None
    next_best_action: Optional[str] = None
    follow_up_date: Optional[date] = None


class InteractionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    hcp_id: str
    rep_name: str
    interaction_date: date
    channel: Channel
    topics_discussed: Optional[str] = None
    products_discussed: list[str] = []
    samples_dropped: list[str] = []
    materials_shared: list[str] = []
    sentiment: Sentiment
    summary: Optional[str] = None
    next_best_action: Optional[str] = None
    follow_up_date: Optional[date] = None
    raw_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ChatRequest(BaseModel):
    thread_id: str
    message: str


class ToolCallTrace(BaseModel):
    tool: str
    args: dict
    result: str


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[ToolCallTrace] = []
