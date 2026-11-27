from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import datetime
from app.schemas.feedback import FeedbackSubmission, FeedbackRecordResponse, SentimentType, PriorityType
from app.services.data_store import RECORDS_STORE
from app.services.preprocessing import TextPreprocessor
from app.services.sentiment import SentimentAnalyzer
from app.services.categorization import CategoryClassifier
from app.services.topic_extraction import TopicExtractor
from app.services.priority_engine import PriorityEngine
from app.database import get_db, is_supabase_connected

router = APIRouter(prefix="/feedback", tags=["Feedback"])

@router.post("", response_model=FeedbackRecordResponse)
async def submit_feedback(submission: FeedbackSubmission):
    """
    Direct feedback intake with instant AI sentiment, categorization,
    topic extraction, and priority scoring.
    """
    cleaned = TextPreprocessor.clean_text(submission.text)
    if not TextPreprocessor.is_valid_feedback(cleaned):
        raise HTTPException(status_code=400, detail="Feedback text must contain at least 3 characters and alphanumeric content.")

    now = datetime.utcnow()
    sent_res = SentimentAnalyzer.analyze(cleaned, rating=submission.rating)
    final_cat = CategoryClassifier.classify(cleaned, override_category=submission.category)
    topics = TopicExtractor.extract_topics(cleaned)
    priority, score, reasoning = PriorityEngine.calculate_priority(
        cleaned, sent_res["sentiment"], sent_res["score"]
    )

    record_dict = {
        "id": f"fb-direct-{int(now.timestamp())}",
        "workspace_id": submission.workspace_id,
        "dataset_id": submission.dataset_id,
        "original_text": submission.text,
        "cleaned_text": cleaned,
        "submission_date": now.isoformat(),
        "rating": submission.rating,
        "department": submission.department,
        "product": submission.product,
        "source_type": submission.source_type or "direct",
        "sentiment": sent_res["sentiment"],
        "sentiment_score": sent_res["score"],
        "category": final_cat,
        "extracted_topics": topics,
        "priority": priority,
        "priority_score": score,
        "priority_reasoning": reasoning,
        "created_at": now.isoformat()
    }

    db = get_db()
    if is_supabase_connected() and db:
        try:
            db.table("feedback_records").insert({
                "id": record_dict["id"],
                "workspace_id": submission.workspace_id,
                "dataset_id": submission.dataset_id,
                "original_text": submission.text,
                "cleaned_text": cleaned,
                "submission_date": now.isoformat(),
                "rating": submission.rating,
                "department": submission.department,
                "product": submission.product,
                "source_type": submission.source_type or "direct",
                "sentiment": sent_res["sentiment"],
                "sentiment_score": float(sent_res["score"]),
                "category": final_cat,
                "extracted_topics": topics,
                "priority": priority,
                "priority_score": float(score),
                "priority_reasoning": reasoning
            }).execute()
        except Exception:
            pass

    RECORDS_STORE.append(record_dict)

    return FeedbackRecordResponse(
        id=record_dict["id"],
        workspace_id=record_dict["workspace_id"],
        dataset_id=record_dict["dataset_id"],
        original_text=record_dict["original_text"],
        cleaned_text=record_dict["cleaned_text"],
        submission_date=now,
        rating=record_dict["rating"],
        department=record_dict["department"],
        product=record_dict["product"],
        source_type=record_dict["source_type"],
        sentiment=SentimentType(record_dict["sentiment"]),
        sentiment_score=record_dict["sentiment_score"],
        category=record_dict["category"],
        extracted_topics=record_dict["extracted_topics"],
        priority=PriorityType(record_dict["priority"]),
        priority_score=record_dict["priority_score"],
        priority_reasoning=record_dict["priority_reasoning"],
        created_at=now
    )

@router.get("", response_model=List[FeedbackRecordResponse])
async def list_feedback(
    workspace_id: str,
    dataset_id: Optional[str] = None,
    sentiment: Optional[SentimentType] = None,
    category: Optional[str] = None,
    priority: Optional[PriorityType] = None,
    search: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    """List filtered feedback records from the persistent store"""
    results = RECORDS_STORE

    if dataset_id:
        results = [r for r in results if r.get("dataset_id") == dataset_id]
    if sentiment:
        results = [r for r in results if r.get("sentiment") == sentiment.value]
    if category and category != "all":
        results = [r for r in results if r.get("category") == category]
    if priority:
        results = [r for r in results if r.get("priority") == priority.value]
    if search:
        s_lower = search.lower()
        results = [
            r for r in results 
            if s_lower in r.get("original_text", "").lower() 
            or any(s_lower in t.lower() for t in r.get("extracted_topics", []))
        ]

    paginated = results[offset : offset + limit]

    output = []
    for r in paginated:
        output.append(FeedbackRecordResponse(
            id=r["id"],
            workspace_id=r.get("workspace_id", workspace_id),
            dataset_id=r.get("dataset_id"),
            original_text=r["original_text"],
            cleaned_text=r.get("cleaned_text"),
            submission_date=datetime.fromisoformat(r["submission_date"]),
            rating=r.get("rating"),
            department=r.get("department"),
            product=r.get("product"),
            source_type=r.get("source_type", "upload"),
            sentiment=SentimentType(r["sentiment"]),
            sentiment_score=r["sentiment_score"],
            category=r["category"],
            extracted_topics=r.get("extracted_topics", []),
            priority=PriorityType(r["priority"]),
            priority_score=r.get("priority_score", 0.0),
            priority_reasoning=r.get("priority_reasoning"),
            created_at=datetime.fromisoformat(r.get("created_at", r["submission_date"]))
        ))

    return output
