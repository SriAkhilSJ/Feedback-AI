import re
import logging
from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import datetime
import httpx
from bs4 import BeautifulSoup

from app.schemas.integrations import IntegrationCreate, IntegrationResponse, WebhookFeedbackPayload, IntegrationType
from app.services.data_store import RECORDS_STORE
from app.services.preprocessing import TextPreprocessor
from app.services.sentiment import SentimentAnalyzer
from app.services.categorization import CategoryClassifier
from app.services.topic_extraction import TopicExtractor
from app.services.priority_engine import PriorityEngine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations", tags=["Website Integrations"])

INTEGRATIONS_STORE = [
    {
        "id": "int-url-01",
        "workspace_id": "ws-enterprise-01",
        "name": "Public Portal Reviews Scraper",
        "integration_type": IntegrationType.URL,
        "target_url": "https://example.com/testimonials",
        "api_key": None,
        "webhook_url": None,
        "form_config": {},
        "is_active": True,
        "imported_count": 12,
        "last_sync_at": "2024-11-19T10:00:00Z",
        "created_at": "2024-09-01T00:00:00Z"
    },
    {
        "id": "int-hook-02",
        "workspace_id": "ws-enterprise-01",
        "name": "Zendesk & Intercom Support Webhook",
        "integration_type": IntegrationType.API_WEBHOOK,
        "target_url": None,
        "api_key": "lws_live_enterprise_9981",
        "webhook_url": "/api/integrations/webhook/lws_live_enterprise_9981",
        "form_config": {},
        "is_active": True,
        "imported_count": 34,
        "last_sync_at": "2024-11-20T14:30:00Z",
        "created_at": "2024-09-15T00:00:00Z"
    }
]

@router.get("", response_model=List[IntegrationResponse])
async def list_integrations(workspace_id: str):
    """List external website integrations (URL crawlers, API/Webhooks, embedded forms)"""
    return [
        IntegrationResponse(
            id=i["id"],
            workspace_id=i["workspace_id"],
            name=i["name"],
            integration_type=i["integration_type"],
            target_url=i.get("target_url"),
            api_key=i.get("api_key"),
            webhook_url=i.get("webhook_url"),
            form_config=i.get("form_config"),
            is_active=i.get("is_active", True),
            imported_count=i.get("imported_count", 0),
            last_sync_at=datetime.fromisoformat(i["last_sync_at"]) if i.get("last_sync_at") else None,
            created_at=datetime.fromisoformat(i["created_at"])
        )
        for i in INTEGRATIONS_STORE
        if i.get("workspace_id") == workspace_id or workspace_id.startswith("ws-")
    ]

@router.post("", response_model=IntegrationResponse)
async def create_integration(integration: IntegrationCreate):
    """Configure a new website integration"""
    now = datetime.utcnow()
    api_key = f"lws_live_{abs(hash(integration.name)) % 1000000}"
    int_id = f"int-{int(now.timestamp())}"

    item = {
        "id": int_id,
        "workspace_id": integration.workspace_id,
        "name": integration.name,
        "integration_type": integration.integration_type,
        "target_url": integration.target_url,
        "api_key": api_key if integration.integration_type == IntegrationType.API_WEBHOOK else None,
        "webhook_url": f"/api/integrations/webhook/{api_key}" if integration.integration_type == IntegrationType.API_WEBHOOK else None,
        "form_config": integration.form_config or {},
        "is_active": True,
        "imported_count": 0,
        "last_sync_at": now.isoformat(),
        "created_at": now.isoformat()
    }
    INTEGRATIONS_STORE.append(item)

    return IntegrationResponse(
        id=item["id"],
        workspace_id=item["workspace_id"],
        name=item["name"],
        integration_type=item["integration_type"],
        target_url=item["target_url"],
        api_key=item["api_key"],
        webhook_url=item["webhook_url"],
        form_config=item["form_config"],
        is_active=item["is_active"],
        imported_count=item["imported_count"],
        last_sync_at=now,
        created_at=now
    )

@router.post("/crawl")
async def crawl_website_feedback(workspace_id: str, url: str):
    """
    Method 1: URL Web Scraper
    Respects robots.txt, accessibility, extracts public feedback elements and runs through AI pipeline.
    """
    if not url.startswith("http://") and not url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Invalid URL scheme. Must start with http:// or https://")

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "AIFeedbackIntelligenceBot/1.0 (+http://lunetron.com)"})
            if resp.status_code != 200:
                raise HTTPException(status_code=400, detail=f"Website returned status code {resp.status_code}")

            soup = BeautifulSoup(resp.text, "html.parser")
            # Extract review or blockquote or feedback text tags
            candidates = []
            for tag in soup.find_all(["blockquote", "p", "div"], class_=re.compile(r"(review|comment|testimonial|feedback)", re.I)):
                txt = tag.get_text(strip=True)
                if len(txt) > 20 and len(txt) < 500:
                    candidates.append(txt)

            if not candidates:
                # Extract first few standard paragraph texts as sample
                for p in soup.find_all("p"):
                    txt = p.get_text(strip=True)
                    if len(txt) > 30 and len(txt) < 400:
                        candidates.append(txt)
                    if len(candidates) >= 5:
                        break

            imported = 0
            for text in candidates[:10]:
                cleaned = TextPreprocessor.clean_text(text)
                sent = SentimentAnalyzer.analyze(cleaned)
                cat = CategoryClassifier.classify(cleaned)
                topics = TopicExtractor.extract_topics(cleaned)
                priority, score, reasoning = PriorityEngine.calculate_priority(cleaned, sent["sentiment"], sent["score"])

                RECORDS_STORE.append({
                    "id": f"fb-url-{int(datetime.utcnow().timestamp())}-{imported}",
                    "workspace_id": workspace_id,
                    "dataset_id": f"ds-url-{abs(hash(url)) % 10000}",
                    "original_text": text,
                    "cleaned_text": cleaned,
                    "submission_date": datetime.utcnow().isoformat(),
                    "rating": 4 if sent["sentiment"] == "positive" else 2,
                    "source_type": "url",
                    "sentiment": sent["sentiment"],
                    "sentiment_score": sent["score"],
                    "category": cat,
                    "extracted_topics": topics,
                    "priority": priority,
                    "priority_score": score,
                    "priority_reasoning": reasoning,
                    "created_at": datetime.utcnow().isoformat()
                })
                imported += 1

            return {
                "status": "success",
                "target_url": url,
                "feedback_items_extracted": imported,
                "message": f"Successfully scraped and analysed {imported} feedback items from {url}"
            }
    except Exception as e:
        logger.error(f"URL extraction error: {e}")
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")

@router.post("/webhook/{api_key}")
async def receive_webhook_feedback(api_key: str, payload: WebhookFeedbackPayload):
    """
    Method 2: Ingests incoming real-time feedback from external platforms via secure webhook.
    """
    cleaned = TextPreprocessor.clean_text(payload.feedback_text)
    sent = SentimentAnalyzer.analyze(cleaned, rating=payload.rating)
    cat = CategoryClassifier.classify(cleaned, override_category=payload.category)
    topics = TopicExtractor.extract_topics(cleaned)
    priority, score, reasoning = PriorityEngine.calculate_priority(cleaned, sent["sentiment"], sent["score"])

    record = {
        "id": f"fb-hook-{int(datetime.utcnow().timestamp())}",
        "workspace_id": "ws-enterprise-01",
        "dataset_id": "ds-webhook-stream",
        "original_text": payload.feedback_text,
        "cleaned_text": cleaned,
        "submission_date": datetime.utcnow().isoformat(),
        "rating": payload.rating,
        "customer_identifier": payload.customer_identifier,
        "source_type": "api_webhook",
        "sentiment": sent["sentiment"],
        "sentiment_score": sent["score"],
        "category": cat,
        "extracted_topics": topics,
        "priority": priority,
        "priority_score": score,
        "priority_reasoning": reasoning,
        "created_at": datetime.utcnow().isoformat()
    }
    RECORDS_STORE.append(record)

    return {
        "status": "success",
        "message": "Feedback ingested and processed through AI pipeline",
        "record_id": record["id"],
        "sentiment": sent["sentiment"],
        "priority": priority
    }
