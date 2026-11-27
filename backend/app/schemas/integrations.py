from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class IntegrationType(str, Enum):
    URL = "url"
    API_WEBHOOK = "api_webhook"
    EMBEDDED_FORM = "embedded_form"

class IntegrationCreate(BaseModel):
    workspace_id: str
    name: str
    integration_type: IntegrationType
    target_url: Optional[str] = None
    form_config: Optional[Dict[str, Any]] = None

class IntegrationResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    integration_type: IntegrationType
    target_url: Optional[str] = None
    api_key: Optional[str] = None
    webhook_url: Optional[str] = None
    form_config: Optional[Dict[str, Any]] = None
    is_active: bool
    imported_count: int
    last_sync_at: Optional[datetime] = None
    created_at: datetime

class WebhookFeedbackPayload(BaseModel):
    api_key: str
    feedback_text: str
    rating: Optional[int] = Field(None, ge=1, le=5)
    category: Optional[str] = None
    customer_identifier: Optional[str] = None
    source: Optional[str] = "webhook"
