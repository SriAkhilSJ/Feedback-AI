from fastapi import APIRouter, Query, HTTPException
from typing import List, Dict, Any, Optional
from datetime import datetime
from collections import defaultdict
from app.services.data_store import RECORDS_STORE, DATASETS_STORE
from app.services.historical_analysis import HistoricalAnalyzer
from app.database import get_db, is_supabase_connected

router = APIRouter(prefix="/trends", tags=["Historical & Trend Analysis"])

@router.get("/monthly")
async def get_monthly_trends(workspace_id: str):
    """Monthly trend of positive, negative, and neutral feedback volumes"""
    records = []
    db = get_db()
    if is_supabase_connected() and db:
        try:
            res = db.table("feedback_records").select("submission_date, sentiment").eq("workspace_id", workspace_id).execute()
            if res.data:
                records = res.data
        except Exception:
            pass

    if not records:
        records = [r for r in RECORDS_STORE if r.get("workspace_id") == workspace_id]
        if not records and RECORDS_STORE:
            records = RECORDS_STORE

    monthly_map = defaultdict(lambda: {"positive": 0, "negative": 0, "neutral": 0})

    for r in records:
        date_str = r.get("submission_date", "")
        try:
            dt = datetime.fromisoformat(date_str)
            month_key = dt.strftime("%b") # e.g. Sep, Oct, Nov
            sentiment = r.get("sentiment", "neutral")
            monthly_map[month_key][sentiment] += 1
        except Exception:
            pass

    order = ["Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"]
    result = []
    for m in order:
        if m in monthly_map:
            result.append({
                "month": m,
                "positive": monthly_map[m]["positive"],
                "negative": monthly_map[m]["negative"],
                "neutral": monthly_map[m]["neutral"]
            })

    if not result:
        # Default fallback if no date parsing succeeded
        for m, counts in monthly_map.items():
            result.append({
                "month": m,
                "positive": counts["positive"],
                "negative": counts["negative"],
                "neutral": counts["neutral"]
            })

    return result

@router.get("/compare")
async def compare_datasets(
    workspace_id: str,
    dataset_a: str,
    dataset_b: str
):
    """
    Historical comparison between two datasets (e.g. September vs November)
    calculating sentiment shifts, complaint reduction rates, and category differences.
    """
    records = RECORDS_STORE
    # Match records by dataset id or keyword
    recs_a = [r for r in records if dataset_a in str(r.get("dataset_id", "")).lower() or dataset_a.lower() in str(r.get("submission_date", "")).lower()]
    recs_b = [r for r in records if dataset_b in str(r.get("dataset_id", "")).lower() or dataset_b.lower() in str(r.get("submission_date", "")).lower()]

    name_a = DATASETS_STORE.get(dataset_a, {}).get("name", dataset_a.replace('-', ' ').title())
    name_b = DATASETS_STORE.get(dataset_b, {}).get("name", dataset_b.replace('-', ' ').title())

    if not recs_a:
        # Fallback to Sep cohort
        recs_a = [r for r in records if "09" in str(r.get("submission_date", "")) or "sep" in str(r.get("dataset_id", "")).lower()]
    if not recs_b:
        # Fallback to Nov cohort
        recs_b = [r for r in records if "11" in str(r.get("submission_date", "")) or "nov" in str(r.get("dataset_id", "")).lower()]

    return HistoricalAnalyzer.compare_cohorts(recs_a, recs_b, name_a=name_a, name_b=name_b)
