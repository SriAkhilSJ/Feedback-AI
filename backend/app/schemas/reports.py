from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ReportRequest(BaseModel):
    workspace_id: str
    report_type: str # 'executive_summary', 'sentiment', 'category', 'issues', 'trends', 'dataset_comparison'
    dataset_ids: Optional[List[str]] = None
    time_range: Optional[str] = "all"
    format: str = "pdf" # 'pdf' or 'csv'

class ReportMetadata(BaseModel):
    title: str
    workspace_name: str
    generated_at: datetime
    total_feedback_analysed: int
    positive_percentage: float
    negative_percentage: float
    neutral_percentage: float
    critical_issues_count: int
    active_datasets_count: int
