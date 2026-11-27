from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
from app.schemas.feedback import PriorityType

class RecommendationStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"

class RecommendationResponse(BaseModel):
    id: str
    workspace_id: str
    issue_id: Optional[str] = None
    title: str
    supporting_evidence: str
    related_feedback_count: int
    priority: PriorityType
    suggested_action: str
    expected_impact: str
    status: RecommendationStatus
    admin_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class RecommendationUpdate(BaseModel):
    status: Optional[RecommendationStatus] = None
    admin_notes: Optional[str] = None
