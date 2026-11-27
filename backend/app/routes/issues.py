from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import datetime
from app.schemas.issues import DetectedIssueResponse, IssueUpdate, IssueStatus
from app.schemas.feedback import PriorityType
from app.services.data_store import ISSUES_STORE
from app.database import get_db, is_supabase_connected

router = APIRouter(prefix="/issues", tags=["Issue Detection & Tracking"])

@router.get("", response_model=List[DetectedIssueResponse])
async def list_issues(workspace_id: str, status: Optional[IssueStatus] = None):
    """Retrieve all detected issues and their resolution tracking status"""
    db = get_db()
    if is_supabase_connected() and db:
        try:
            q = db.table("detected_issues").select("*").eq("workspace_id", workspace_id)
            if status:
                q = q.eq("status", status.value)
            res = q.order("created_at", desc=True).execute()
            if res.data:
                return [
                    DetectedIssueResponse(
                        id=str(row["id"]),
                        workspace_id=row["workspace_id"],
                        title=row["title"],
                        category=row["category"],
                        priority=PriorityType(row["priority"]),
                        severity=float(row.get("severity", 0.0)),
                        status=IssueStatus(row.get("status", "pending")),
                        feedback_count=row.get("feedback_count", 1),
                        first_detected_at=datetime.fromisoformat(row["first_detected_at"]),
                        latest_reported_at=datetime.fromisoformat(row["latest_reported_at"]),
                        trend_direction=row.get("trend_direction", "stable"),
                        action_taken=row.get("action_taken"),
                        resolved_at=datetime.fromisoformat(row["resolved_at"]) if row.get("resolved_at") else None,
                        created_at=datetime.fromisoformat(row["created_at"]) if row.get("created_at") else datetime.utcnow()
                    )
                    for row in res.data
                ]
        except Exception:
            pass

    issues = [i for i in ISSUES_STORE if i.get("workspace_id") == workspace_id]
    if not issues and ISSUES_STORE:
        issues = ISSUES_STORE
    if status:
        issues = [i for i in issues if i.get("status") == status.value]

    output = []
    for iss in issues:
        output.append(DetectedIssueResponse(
            id=iss["id"],
            workspace_id=iss.get("workspace_id", workspace_id),
            title=iss["title"],
            category=iss["category"],
            priority=PriorityType(iss["priority"]),
            severity=iss["severity"],
            status=IssueStatus(iss.get("status", "pending")),
            feedback_count=iss["feedback_count"],
            first_detected_at=datetime.fromisoformat(iss["first_detected_at"]),
            latest_reported_at=datetime.fromisoformat(iss["latest_reported_at"]),
            trend_direction=iss.get("trend_direction", "stable"),
            action_taken=iss.get("action_taken"),
            resolved_at=datetime.fromisoformat(iss["resolved_at"]) if iss.get("resolved_at") else None,
            created_at=datetime.fromisoformat(iss.get("created_at", iss["first_detected_at"]))
        ))
    return output

@router.patch("/{issue_id}", response_model=DetectedIssueResponse)
async def update_issue(issue_id: str, update: IssueUpdate):
    """Update issue status (Pending -> In Progress -> Resolved) and recorded actions"""
    now = datetime.utcnow()
    for iss in ISSUES_STORE:
        if iss["id"] == issue_id:
            if update.status:
                iss["status"] = update.status.value
                if update.status == IssueStatus.RESOLVED:
                    iss["resolved_at"] = now.isoformat()
            if update.action_taken:
                iss["action_taken"] = update.action_taken
            if update.priority:
                iss["priority"] = update.priority.value

            return DetectedIssueResponse(
                id=iss["id"],
                workspace_id=iss.get("workspace_id", "ws-default"),
                title=iss["title"],
                category=iss["category"],
                priority=PriorityType(iss["priority"]),
                severity=iss["severity"],
                status=IssueStatus(iss["status"]),
                feedback_count=iss["feedback_count"],
                first_detected_at=datetime.fromisoformat(iss["first_detected_at"]),
                latest_reported_at=datetime.fromisoformat(iss["latest_reported_at"]),
                trend_direction=iss.get("trend_direction", "stable"),
                action_taken=iss.get("action_taken"),
                resolved_at=datetime.fromisoformat(iss["resolved_at"]) if iss.get("resolved_at") else None,
                created_at=datetime.fromisoformat(iss.get("created_at", iss["first_detected_at"]))
            )

    raise HTTPException(status_code=404, detail="Issue not found")
