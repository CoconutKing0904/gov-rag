from pydantic import BaseModel
from typing import Optional, Dict, List

class QueryRequest(BaseModel):
    question: str
    max_length: Optional[int] = 4096
    session_id: Optional[str] = None

class ChatRequest(BaseModel):
    user_input: str
    session_id: Optional[str] = None

class SessionResponse(BaseModel):
    session_id: str
    message: str
