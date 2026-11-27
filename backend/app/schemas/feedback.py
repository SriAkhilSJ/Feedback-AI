from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class SentimentType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"

class PriorityType(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class FeedbackSubmission(BaseModel):
    title: Optional[str] = None
    text: str = Field(..., min_length=3)
    category: Optional[str] = "Other"
    rating: Optional[int] = Field(None, ge=1, le=5)
    department: Optional[str] = None
    product: Optional[str] = None
    is_anonymous: bool = False
    customer_identifier: Optional[str] = None
    workspace_id: str
    dataset_id: Optional[str] = None
    source_type: Optional[str] = "direct"

class FeedbackRecordResponse(BaseModel):
    id: str
    workspace_id: str
    dataset_id: Optional[str] = None
    issue_id: Optional[str] = None
    original_text: str
    cleaned_text: Optional[str] = None
    submission_date: datetime
    rating: Optional[int] = None
    department: Optional[str] = None
    product: Optional[str] = None
    source_type: str
    sentiment: SentimentType
    sentiment_score: float
    category: str
    extracted_topics: List[str] = []
    priority: PriorityType
    priority_score: float
    priority_reasoning: Optional[str] = None
    created_at: datetime

class FeedbackFilter(BaseModel):
    workspace_id: str
    dataset_id: Optional[str] = None
    sentiment: Optional[SentimentType] = None
    category: Optional[str] = None
    priority: Optional[PriorityType] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    search: Optional[str] = None
    limit: int = 50
    offset: int = 0
