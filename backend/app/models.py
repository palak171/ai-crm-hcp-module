import enum
import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class Channel(str, enum.Enum):
    visit = "visit"
    call = "call"
    email = "email"
    conference = "conference"
    virtual_meeting = "virtual_meeting"


class Sentiment(str, enum.Enum):
    positive = "positive"
    neutral = "neutral"
    negative = "negative"


class HCP(Base):
    __tablename__ = "hcps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    specialty: Mapped[str] = mapped_column(String(120), nullable=False)
    institution: Mapped[str] = mapped_column(String(200), nullable=False)
    city: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(200), nullable=True)
    phone: Mapped[str] = mapped_column(String(40), nullable=True)
    preferred_channel: Mapped[Channel] = mapped_column(
        Enum(Channel), default=Channel.visit
    )

    interactions: Mapped[list["Interaction"]] = relationship(
        back_populates="hcp", cascade="all, delete-orphan"
    )


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    hcp_id: Mapped[str] = mapped_column(ForeignKey("hcps.id"), nullable=False)
    rep_name: Mapped[str] = mapped_column(String(120), nullable=False)
    interaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    channel: Mapped[Channel] = mapped_column(Enum(Channel), default=Channel.visit)

    topics_discussed: Mapped[str] = mapped_column(Text, nullable=True)
    products_discussed: Mapped[list] = mapped_column(JSON, default=list)
    samples_dropped: Mapped[list] = mapped_column(JSON, default=list)
    materials_shared: Mapped[list] = mapped_column(JSON, default=list)
    sentiment: Mapped[Sentiment] = mapped_column(
        Enum(Sentiment), default=Sentiment.neutral
    )

    summary: Mapped[str] = mapped_column(Text, nullable=True)
    next_best_action: Mapped[str] = mapped_column(Text, nullable=True)
    follow_up_date: Mapped[date] = mapped_column(Date, nullable=True)
    raw_notes: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    hcp: Mapped["HCP"] = relationship(back_populates="interactions")
