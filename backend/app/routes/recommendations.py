from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import datetime
from app.schemas.recommendations import RecommendationResponse, RecommendationUpdate, RecommendationStatus
from app.schemas.feedback import PriorityType
from app.services.data_store import RECOMMENDATIONS_STORE

router = APIRouter(prefix="/recommendations", tags=["AI Recommendations"])

@router.get("", response_model=List[RecommendationResponse])
async def list_recommendations(workspace_id: str, status: Optional[RecommendationStatus] = None):
    """Retrieve grounded AI recommendations for a workspace"""
    recs = RECOMMENDATIONS_STORE
    if status:
        recs = [r for r in recs if r.get("status") == status.value]

    output = []
    for r in recs:
        output.append(RecommendationResponse(
            id=r["id"],
            workspace_id=r.get("workspace_id", workspace_id),
            issue_id=r.get("issue_id"),
            title=r["title"],
            supporting_evidence=r["supporting_evidence"],
            related_feedback_count=r.get("related_feedback_count", 1),
            priority=PriorityType(r.get("priority", "medium")),
            suggested_action=r["suggested_action"],
            expected_impact=r["expected_impact"],
            status=RecommendationStatus(r.get("status", "pending")),
            admin_notes=r.get("admin_notes"),
            created_at=datetime.fromisoformat(r["created_at"]),
            updated_at=datetime.fromisoformat(r.get("updated_at", r["created_at"]))
        ))
    return output

@router.patch("/{rec_id}", response_model=RecommendationResponse)
async def update_recommendation(rec_id: str, update: RecommendationUpdate):
    """Update recommendation status (accept, reject, in_progress, completed) and notes"""
    now = datetime.utcnow()
    for r in RECOMMENDATIONS_STORE:
        if r["id"] == rec_id:
            if update.status:
                r["status"] = update.status.value
            if update.admin_notes is not None:
                r["admin_notes"] = update.admin_notes
            r["updated_at"] = now.isoformat()

            return RecommendationResponse(
                id=r["id"],
                workspace_id=r.get("workspace_id", "ws-default"),
                issue_id=r.get("issue_id"),
                title=r["title"],
                supporting_evidence=r["supporting_evidence"],
                related_feedback_count=r.get("related_feedback_count", 1),
                priority=PriorityType(r.get("priority", "medium")),
                suggested_action=r["suggested_action"],
                expected_impact=r["expected_impact"],
                status=RecommendationStatus(r["status"]),
                admin_notes=r.get("admin_notes"),
                created_at=datetime.fromisoformat(r["created_at"]),
                updated_at=now
            )

    raise HTTPException(status_code=404, detail="Recommendation not found")
