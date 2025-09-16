# ------------------------
# Pydantic Schemas
# ------------------------
from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, Field

class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"] = "user"
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage] = Field(..., description="Conversation so far including the user's latest message")
    user_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class Action(BaseModel):
    type: Literal["book_appointment", "contact_support", "whatsapp"]
    label: str
    payload: Optional[Dict[str, Any]] = None

class Escalation(BaseModel):
    is_critical: bool = False
    keywords: List[str] = []

class ChatResponse(BaseModel):
    reply: str
    actions: List[Action] = []
    escalation: Escalation = Escalation()

class EscalateRequest(BaseModel):
    user_id: Optional[str] = None
    name: Optional[str] = None
    phone: Optional[str] = None
    summary: str
    channel: Literal["whatsapp", "email", "all"] = "all"