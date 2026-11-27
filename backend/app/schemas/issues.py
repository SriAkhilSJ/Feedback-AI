from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
from app.schemas.feedback import PriorityType

class IssueStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"

class DetectedIssueResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    category: str
    priority: PriorityType
    severity: float
    status: IssueStatus
    feedback_count: int
    first_detected_at: datetime
    latest_reported_at: datetime
    trend_direction: str # 'increasing', 'decreasing', 'stable'
    action_taken: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime

class IssueUpdate(BaseModel):
    status: Optional[IssueStatus] = None
    priority: Optional[PriorityType] = None
    action_taken: Optional[str] = None
