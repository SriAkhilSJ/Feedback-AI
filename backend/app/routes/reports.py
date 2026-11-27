from fastapi import APIRouter, HTTPException, Response
from typing import Optional
from datetime import datetime
from app.schemas.reports import ReportRequest
from app.services.report_generator import ReportGenerator
from app.services.data_store import RECORDS_STORE, ISSUES_STORE, RECOMMENDATIONS_STORE

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.post("/generate")
async def generate_report(request: ReportRequest):
    """Generate executive summary or analytical reports in PDF or CSV"""
    now = datetime.utcnow()
    report_id = f"rep-{int(now.timestamp())}"
    return {
        "status": "success",
        "report_id": report_id,
        "download_url": f"/api/reports/download/{report_id}?format={request.format}&type={request.report_type}",
        "metadata": {
            "title": f"Executive Feedback Intelligence Report ({request.report_type.replace('_', ' ').title()})",
            "workspace_name": "Lunetron Enterprise",
            "generated_at": now.isoformat(),
            "format": request.format
        }
    }

@router.get("/download/{report_id}")
async def download_report(
    report_id: str,
    format: str = "pdf",
    type: str = "executive_summary",
    workspace_id: Optional[str] = "ws-enterprise-01"
):
    """Download the compiled PDF or CSV report"""
    records = RECORDS_STORE
    issues = ISSUES_STORE
    recommendations = RECOMMENDATIONS_STORE

    if format.lower() == "pdf":
        pdf_bytes = ReportGenerator.generate_pdf_report(
            workspace_name="Active Workspace",
            records=records,
            issues=issues,
            recommendations=recommendations,
            report_type=type
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=Feedback_Intelligence_Report_{report_id}.pdf"}
        )
    else: # CSV
        csv_str = ReportGenerator.generate_csv_report(records)
        return Response(
            content=csv_str,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=Feedback_Records_Export_{report_id}.csv"}
        )
