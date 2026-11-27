from fastapi import APIRouter, Query
from typing import Dict, Any, Optional
from collections import Counter
from app.services.data_store import RECORDS_STORE, ISSUES_STORE, DATASETS_STORE
from app.database import get_db, is_supabase_connected

router = APIRouter(prefix="/analysis", tags=["Feedback Analysis"])

def _fetch_records_and_meta(workspace_id: str, dataset_id: Optional[str] = None):
    """
    Fetches real records, issues, and datasets from Supabase Cloud if available,
    falling back to resilient data store.
    """
    db = get_db()
    if is_supabase_connected() and db:
        try:
            q = db.table("feedback_records").select("*").eq("workspace_id", workspace_id)
            if dataset_id:
                q = q.eq("dataset_id", dataset_id)
            res_rec = q.execute()
            
            q_iss = db.table("detected_issues").select("*").eq("workspace_id", workspace_id)
            res_iss = q_iss.execute()
            
            q_ds = db.table("datasets").select("*").eq("workspace_id", workspace_id)
            res_ds = q_ds.execute()
            
            if res_rec.data or res_iss.data or res_ds.data:
                return res_rec.data or [], res_iss.data or [], res_ds.data or []
        except Exception:
            pass

    # Fallback to local store filtered by workspace
    records = [r for r in RECORDS_STORE if r.get("workspace_id") == workspace_id]
    if not records and RECORDS_STORE:
        # Default workspace match
        records = RECORDS_STORE

    issues = [i for i in ISSUES_STORE if i.get("workspace_id") == workspace_id]
    if not issues and ISSUES_STORE:
        issues = ISSUES_STORE

    datasets = [d for d in DATASETS_STORE.values() if d.get("workspace_id") == workspace_id]
    if not datasets and DATASETS_STORE:
        datasets = list(DATASETS_STORE.values())

    if dataset_id:
        records = [r for r in records if r.get("dataset_id") == dataset_id]
        issues = [i for i in issues if dataset_id in str(i.get("id"))]

    return records, issues, datasets

@router.get("/overview")
async def get_overview_statistics(
    workspace_id: str,
    dataset_id: Optional[str] = None,
    time_range: Optional[str] = "all"
):
    """
    Returns actual KPI statistics calculated from real database records:
    total count, positive/negative/neutral breakdown, issue counts, active datasets.
    """
    records, issues, datasets = _fetch_records_and_meta(workspace_id, dataset_id)

    total = len(records)
    pos = sum(1 for r in records if r.get("sentiment") == "positive")
    neg = sum(1 for r in records if r.get("sentiment") == "negative")
    neu = total - (pos + neg)

    critical_count = sum(1 for i in issues if i.get("priority") == "critical")
    resolved_count = sum(1 for i in issues if i.get("status") == "resolved")

    return {
        "workspace_id": workspace_id,
        "total_feedback": total,
        "positive_count": pos,
        "negative_count": neg,
        "neutral_count": neu,
        "positive_percentage": round((pos / (total or 1)) * 100, 1) if total > 0 else 0.0,
        "negative_percentage": round((neg / (total or 1)) * 100, 1) if total > 0 else 0.0,
        "neutral_percentage": round((neu / (total or 1)) * 100, 1) if total > 0 else 0.0,
        "critical_issues": critical_count,
        "total_issues": len(issues),
        "resolved_issues": resolved_count,
        "active_datasets": len(datasets)
    }

@router.get("/categories")
async def get_category_distribution(
    workspace_id: str,
    dataset_id: Optional[str] = None
):
    """Category breakdown with actual positive vs negative counts"""
    records, _, _ = _fetch_records_and_meta(workspace_id, dataset_id)

    cat_map = {}
    for r in records:
        cat = r.get("category", "Other")
        if cat not in cat_map:
            cat_map[cat] = {"category": cat, "positive": 0, "negative": 0, "total": 0}
        cat_map[cat]["total"] += 1
        if r.get("sentiment") == "positive":
            cat_map[cat]["positive"] += 1
        elif r.get("sentiment") == "negative":
            cat_map[cat]["negative"] += 1

    return list(cat_map.values())

@router.get("/sentiments")
async def get_sentiment_distribution(
    workspace_id: str,
    dataset_id: Optional[str] = None
):
    """Detailed sentiment metrics"""
    records, _, _ = _fetch_records_and_meta(workspace_id, dataset_id)
    total = len(records)
    pos = sum(1 for r in records if r.get("sentiment") == "positive")
    neg = sum(1 for r in records if r.get("sentiment") == "negative")
    neu = total - (pos + neg)

    return {
        "total": total,
        "positive": pos,
        "negative": neg,
        "neutral": neu,
        "positive_percentage": round((pos / (total or 1)) * 100, 1) if total > 0 else 0.0,
        "negative_percentage": round((neg / (total or 1)) * 100, 1) if total > 0 else 0.0,
        "neutral_percentage": round((neu / (total or 1)) * 100, 1) if total > 0 else 0.0
    }

    total = len(records)
    pos = sum(1 for r in records if r.get("sentiment") == "positive")
    neg = sum(1 for r in records if r.get("sentiment") == "negative")
    neu = total - (pos + neg)
    avg_score = round(sum(r.get("sentiment_score", 0.0) for r in records) / (total or 1), 4)

    return {
        "positive": pos,
        "negative": neg,
        "neutral": neu,
        "average_score": avg_score
    }
