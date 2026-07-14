import datetime as dt
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from database import Base


class HCP(Base):
    """A Healthcare Professional (doctor, pharmacist, etc.)"""
    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    specialty = Column(String(120), nullable=True)
    hospital = Column(String(150), nullable=True)
    email = Column(String(120), nullable=True)
    phone = Column(String(30), nullable=True)
    tier = Column(String(20), default="B")  # A/B/C prioritization tier
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    interactions = relationship("Interaction", back_populates="hcp", cascade="all, delete-orphan")


class Interaction(Base):
    """A single logged interaction (visit, call, email) between a rep and an HCP."""
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False)

    interaction_type = Column(String(30), default="Visit")  # Visit / Call / Email / Conference
    interaction_date = Column(DateTime, default=dt.datetime.utcnow)
    products_discussed = Column(String(300), nullable=True)  # comma separated
    topics = Column(Text, nullable=True)
    sentiment = Column(String(20), nullable=True)  # Positive / Neutral / Negative
    samples_distributed = Column(String(300), nullable=True)
    materials_shared = Column(String(300), nullable=True)
    next_steps = Column(Text, nullable=True)

    raw_notes = Column(Text, nullable=True)       # original free-text/chat input from rep
    ai_summary = Column(Text, nullable=True)       # LLM generated summary
    source = Column(String(20), default="form")    # "form" or "chat"

    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")
    followups = relationship("FollowUp", back_populates="interaction", cascade="all, delete-orphan")


class FollowUp(Base):
    """A follow-up task scheduled off the back of an interaction."""
    __tablename__ = "followups"

    id = Column(Integer, primary_key=True, index=True)
    interaction_id = Column(Integer, ForeignKey("interactions.id"), nullable=False)
    due_date = Column(DateTime, nullable=False)
    task = Column(String(300), nullable=False)
    status = Column(String(20), default="Pending")  # Pending / Done

    interaction = relationship("Interaction", back_populates="followups")


class ChatSession(Base):
    """Stores a conversational logging session's message history for the agent's memory."""
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), unique=True, index=True)
    messages_json = Column(Text, default="[]")
    last_interaction_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)
