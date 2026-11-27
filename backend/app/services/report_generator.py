import io
import csv
from datetime import datetime
from typing import List, Dict, Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

class ReportGenerator:
    @staticmethod
    def generate_pdf_report(
        workspace_name: str,
        records: List[Dict[str, Any]],
        issues: List[Dict[str, Any]],
        recommendations: List[Dict[str, Any]],
        report_type: str = "executive_summary"
    ) -> bytes:
        """
        Compiles a professional PDF report containing executive KPIs,
        sentiment breakdown, detected recurring issues, and AI recommendations.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontSize=20,
            leading=24,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=6
        )

        subtitle_style = ParagraphStyle(
            'ReportSubtitle',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#64748b'),
            spaceAfter=15
        )

        heading2_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor('#4338ca'),
            spaceBefore=12,
            spaceAfter=6
        )

        body_style = ParagraphStyle(
            'ReportBody',
            parent=styles['Normal'],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor('#334155')
        )

        story = []

        # Header
        story.append(Paragraph(f"AI Feedback Intelligence Audit Report", title_style))
        story.append(Paragraph(f"Workspace: <b>{workspace_name}</b> | Generated: {datetime.utcnow().strftime('%B %d, %Y')} | Lunetron Web Services", subtitle_style))
        story.append(Spacer(1, 10))

        # KPI Summary Table
        total = len(records)
        pos = sum(1 for r in records if r.get("sentiment") == "positive")
        neg = sum(1 for r in records if r.get("sentiment") == "negative")
        neu = total - (pos + neg)

        story.append(Paragraph("1. Executive Intelligence Overview", heading2_style))
        kpi_data = [
            ["Metric", "Value", "Percentage / Significance"],
            ["Total Feedback Analysed", str(total), "100.0%"],
            ["Positive Feedback", str(pos), f"{round(pos/(total or 1)*100, 1)}%"],
            ["Negative Complaints", str(neg), f"{round(neg/(total or 1)*100, 1)}%"],
            ["Neutral Feedback", str(neu), f"{round(neu/(total or 1)*100, 1)}%"],
            ["Clustered Issues Detected", str(len(issues)), "Recurring problem groups"],
            ["Actionable Recommendations", str(len(recommendations)), "Synthesized action plan"],
        ]

        t_kpi = Table(kpi_data, colWidths=[200, 100, 200])
        t_kpi.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ]))
        story.append(t_kpi)
        story.append(Spacer(1, 14))

        # Top Detected Issues Table
        story.append(Paragraph("2. Top Detected Recurring Issues & Status", heading2_style))
        issue_data = [["Issue Title", "Category", "Complaints", "Priority", "Status"]]
        for iss in issues[:8]:
            issue_data.append([
                iss.get("title", "")[:35],
                iss.get("category", "")[:18],
                str(iss.get("feedback_count", 1)),
                iss.get("priority", "medium").upper(),
                iss.get("status", "pending").replace('_', ' ').title()
            ])

        t_issues = Table(issue_data, colWidths=[180, 100, 70, 75, 75])
        t_issues.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ede9fe')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#4c1d95')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ]))
        story.append(t_issues)
        story.append(Spacer(1, 14))

        # Grounded Recommendations
        story.append(Paragraph("3. AI Actionable Recommendations & Expected Impact", heading2_style))
        for idx, rec in enumerate(recommendations[:4]):
            story.append(Paragraph(f"<b>{idx+1}. {rec.get('title')}</b> [{rec.get('priority', 'medium').upper()} Priority]", body_style))
            story.append(Paragraph(f"• <i>Evidence:</i> {rec.get('supporting_evidence')}", body_style))
            story.append(Paragraph(f"• <i>Suggested Action:</i> {rec.get('suggested_action')}", body_style))
            story.append(Paragraph(f"• <i>Expected Impact:</i> {rec.get('expected_impact')}", body_style))
            story.append(Spacer(1, 6))

        # Build PDF document
        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes

    @staticmethod
    def generate_csv_report(records: List[Dict[str, Any]]) -> str:
        """
        Exports feedback records and AI scores as a CSV string.
        """
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Feedback ID", "Submission Date", "Original Feedback Text", "Sentiment",
            "Sentiment Score", "Category", "Extracted Topics", "Priority", "Priority Score"
        ])
        for r in records:
            writer.writerow([
                r.get("id", ""),
                r.get("submission_date", ""),
                r.get("original_text", ""),
                r.get("sentiment", ""),
                r.get("sentiment_score", ""),
                r.get("category", ""),
                "; ".join(r.get("extracted_topics", [])),
                r.get("priority", ""),
                r.get("priority_score", "")
            ])
        return output.getvalue()
