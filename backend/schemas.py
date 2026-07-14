import datetime as dt
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class HCPBase(BaseModel):
    name: str
    specialty: Optional[str] = None
    hospital: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    tier: Optional[str] = "B"


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: dt.datetime


class InteractionBase(BaseModel):
    hcp_id: int
    interaction_type: Optional[str] = "Visit"
    interaction_date: Optional[dt.datetime] = None
    products_discussed: Optional[str] = None
    topics: Optional[str] = None
    sentiment: Optional[str] = None
    samples_distributed: Optional[str] = None
    materials_shared: Optional[str] = None
    next_steps: Optional[str] = None
    raw_notes: Optional[str] = None


class InteractionCreate(InteractionBase):
    source: Optional[str] = "form"


class InteractionUpdate(BaseModel):
    interaction_type: Optional[str] = None
    interaction_date: Optional[dt.datetime] = None
    products_discussed: Optional[str] = None
    topics: Optional[str] = None
    sentiment: Optional[str] = None
    samples_distributed: Optional[str] = None
    materials_shared: Optional[str] = None
    next_steps: Optional[str] = None
    raw_notes: Optional[str] = None


class InteractionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    hcp_id: int
    interaction_type: str
    interaction_date: dt.datetime
    products_discussed: Optional[str] = None
    topics: Optional[str] = None
    sentiment: Optional[str] = None
    samples_distributed: Optional[str] = None
    materials_shared: Optional[str] = None
    next_steps: Optional[str] = None
    raw_notes: Optional[str] = None
    ai_summary: Optional[str] = None
    source: str
    created_at: dt.datetime
    updated_at: dt.datetime


class FollowUpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    interaction_id: int
    due_date: dt.datetime
    task: str
    status: str


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    session_id: str
    message: str
    # Optional hint so the agent doesn't have to guess which HCP is being discussed
    hcp_id: Optional[int] = None


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: List[str] = []
    interaction: Optional[InteractionOut] = None
