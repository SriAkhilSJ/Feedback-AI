import os
import logging
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.schemas.datasets import DatasetResponse, ColumnMappingRequest, JobStatus
from app.services.file_processor import FileProcessor
from app.services.data_store import DATASETS_STORE, RECORDS_STORE, ISSUES_STORE, RECOMMENDATIONS_STORE
from app.database import get_db, is_supabase_connected

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload", tags=["Upload & Datasets"])

@router.post("/files")
async def upload_files(
    workspace_id: str = Form(...),
    time_period: Optional[str] = Form(None),
    files: List[UploadFile] = File(...)
):
    """
    Ingests single or multiple CSV / Excel files.
    Applies automatic column detection, NLP analysis, issue clustering, and recommendations.
    """
    results = []

    for upload in files:
        filename = upload.filename
        try:
            content = await upload.read()
            processed = FileProcessor.process_dataset(
                file_bytes=content,
                filename=filename,
                workspace_id=workspace_id,
                time_period=time_period
            )

            ds_meta = processed["dataset"]
            DATASETS_STORE[ds_meta["id"]] = ds_meta
            RECORDS_STORE.extend(processed["records"])
            ISSUES_STORE.extend(processed["issues"])
            RECOMMENDATIONS_STORE.extend(processed["recommendations"])

            # Sync to Supabase if connected
            db = get_db()
            if is_supabase_connected() and db:
                try:
                    db.table("datasets").insert({
                        "id": ds_meta["id"],
                        "workspace_id": workspace_id,
                        "name": ds_meta["name"],
                        "file_name": ds_meta["file_name"],
                        "file_type": ds_meta["file_type"],
                        "total_records": ds_meta["total_records"],
                        "processed_records": ds_meta["processed_records"],
                        "failed_records": ds_meta["failed_records"],
                        "duplicate_records": ds_meta["duplicate_records"],
                        "time_period": ds_meta["time_period"],
                        "status": "completed"
                    }).execute()

                    # Batch insert feedback records into Supabase
                    fb_batch = []
                    for r in processed["records"]:
                        fb_batch.append({
                            "id": r["id"],
                            "workspace_id": workspace_id,
                            "dataset_id": ds_meta["id"],
                            "original_text": r["original_text"],
                            "cleaned_text": r.get("cleaned_text"),
                            "customer_identifier": r.get("customer_identifier"),
                            "submission_date": r.get("submission_date"),
                            "rating": r.get("rating"),
                            "source_type": r.get("source_type", "upload"),
                            "sentiment": r["sentiment"],
                            "sentiment_score": float(r.get("sentiment_score", 0.0)),
                            "category": r.get("category", "Other"),
                            "extracted_topics": r.get("extracted_topics", []),
                            "priority": r.get("priority", "low"),
                            "priority_score": float(r.get("priority_score", 0.0)),
                            "priority_reasoning": r.get("priority_reasoning")
                        })
                    if fb_batch:
                        # Insert in chunks of 50 to avoid payload limits
                        for i in range(0, len(fb_batch), 50):
                            db.table("feedback_records").insert(fb_batch[i:i+50]).execute()

                    # Upsert detected issues. Issue ids are deterministic per title, so the
                    # same complaint recurring across cohorts must merge into one row instead
                    # of raising a duplicate-key error. Existing rows keep their resolution
                    # status (ignore_duplicates) so the resolution loop is never reset.
                    iss_batch = {}
                    for iss in processed["issues"]:
                        iss_batch[iss["id"]] = {
                            "id": iss["id"],
                            "workspace_id": workspace_id,
                            "title": iss["title"],
                            "category": iss["category"],
                            "priority": iss["priority"],
                            "severity": float(iss.get("severity", 0.0)),
                            "status": iss.get("status", "pending"),
                            "feedback_count": iss.get("feedback_count", 1),
                            "first_detected_at": iss.get("first_detected_at"),
                            "latest_reported_at": iss.get("latest_reported_at"),
                            "trend_direction": iss.get("trend_direction", "stable")
                        }
                    if iss_batch:
                        db.table("detected_issues").upsert(
                            list(iss_batch.values()), on_conflict="id", ignore_duplicates=True
                        ).execute()

                    # Persist grounded recommendations generated for this dataset
                    rec_batch = {}
                    for rec in processed.get("recommendations", []):
                        rec_batch[rec["id"]] = {
                            "id": rec["id"],
                            "workspace_id": workspace_id,
                            "issue_id": rec.get("issue_id"),
                            "title": rec["title"],
                            "supporting_evidence": rec["supporting_evidence"],
                            "related_feedback_count": rec.get("related_feedback_count", 0),
                            "priority": rec.get("priority", "medium"),
                            "suggested_action": rec["suggested_action"],
                            "expected_impact": rec["expected_impact"],
                            "status": rec.get("status", "pending"),
                            "admin_notes": rec.get("admin_notes")
                        }
                    if rec_batch:
                        db.table("recommendations").upsert(
                            list(rec_batch.values()), on_conflict="id", ignore_duplicates=True
                        ).execute()

                except Exception as e:
                    logger.warning(f"Could not persist dataset and records to Supabase: {e}")

            results.append({
                "status": "success",
                "dataset": ds_meta,
                "summary": processed["summary"]
            })
        except Exception as e:
            logger.error(f"Error processing file {filename}: {str(e)}")
            results.append({
                "status": "failed",
                "filename": filename,
                "error": str(e)
            })

    return results

@router.get("/datasets", response_model=List[DatasetResponse])
async def get_datasets(workspace_id: str):
    """Retrieve all datasets for a workspace"""
    db = get_db()
    if is_supabase_connected() and db:
        try:
            res = db.table("datasets").select("*").eq("workspace_id", workspace_id).execute()
            if res.data:
                return res.data
        except Exception:
            pass

    # Filter local store by workspace
    return [
        DatasetResponse(
            id=d["id"],
            workspace_id=d.get("workspace_id", workspace_id),
            name=d["name"],
            file_name=d["file_name"],
            file_type=d["file_type"],
            total_records=d["total_records"],
            processed_records=d["processed_records"],
            failed_records=d["failed_records"],
            duplicate_records=d["duplicate_records"],
            time_period=d["time_period"],
            status=JobStatus.COMPLETED,
            created_at=datetime.fromisoformat(d["created_at"]),
            updated_at=datetime.utcnow()
        )
        for d in DATASETS_STORE.values()
    ]

@router.post("/load-samples")
async def load_sample_datasets(workspace_id: str = Form(...)):
    """
    Loads realistic September, October, and November sample cohorts for instant demonstration.
    """
    sample_files = [
        ("September_Feedback.csv", "September 2024"),
        ("October_Feedback.xlsx", "October 2024"),
        ("November_Feedback.csv", "November 2024"),
    ]

    loaded = []
    for fname, period in sample_files:
        fpath = os.path.join("sample_data", fname)
        if not os.path.exists(fpath):
            fpath = os.path.join("backend", "sample_data", fname)

        if os.path.exists(fpath):
            with open(fpath, "rb") as f:
                content = f.read()
                processed = FileProcessor.process_dataset(
                    file_bytes=content,
                    filename=fname,
                    workspace_id=workspace_id,
                    time_period=period
                )
                ds_meta = processed["dataset"]
                DATASETS_STORE[ds_meta["id"]] = ds_meta
                RECORDS_STORE.extend(processed["records"])
                ISSUES_STORE.extend(processed["issues"])
                RECOMMENDATIONS_STORE.extend(processed["recommendations"])
                loaded.append(ds_meta["name"])

    return {
        "status": "success",
        "message": f"Loaded {len(loaded)} demonstration datasets: {', '.join(loaded)}",
        "datasets_loaded": loaded
    }

@router.delete("/clear-samples")
async def clear_sample_datasets(workspace_id: str):
    """Allows removing demonstration data"""
    DATASETS_STORE.clear()
    RECORDS_STORE.clear()
    ISSUES_STORE.clear()
    RECOMMENDATIONS_STORE.clear()
    return {"status": "success", "message": "Demonstration datasets cleared"}
