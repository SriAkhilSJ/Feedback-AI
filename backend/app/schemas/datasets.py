from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class JobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class DatasetCreate(BaseModel):
    name: str = Field(..., min_length=1)
    workspace_id: str
    time_period: Optional[str] = None
    file_type: Optional[str] = "csv"

class DatasetResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    file_size_bytes: Optional[int] = None
    total_records: int = 0
    processed_records: int = 0
    failed_records: int = 0
    duplicate_records: int = 0
    time_period: Optional[str] = None
    status: JobStatus = JobStatus.COMPLETED
    created_at: datetime
    updated_at: datetime

class ColumnMappingRequest(BaseModel):
    dataset_id: str
    feedback_column: str
    date_column: Optional[str] = None
    rating_column: Optional[str] = None
    category_column: Optional[str] = None
    department_column: Optional[str] = None
    product_column: Optional[str] = None
    customer_id_column: Optional[str] = None
