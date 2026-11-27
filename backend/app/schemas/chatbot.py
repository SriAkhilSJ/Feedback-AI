from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ChatQuery(BaseModel):
    workspace_id: str
    message: str
    conversation_id: Optional[str] = None
    dataset_ids: Optional[List[str]] = None
    date_filter: Optional[str] = None # e.g. "last_30_days", "all"

class ChatSource(BaseModel):
    id: str
    type: str # 'feedback', 'dataset', 'issue'
    snippet: str
    similarity: Optional[float] = None

class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    sources_cited: List[ChatSource] = []
    structured_data: Optional[Dict[str, Any]] = None
    created_at: datetime

class ChatConversationResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    created_at: datetime
    updated_at: datetime
