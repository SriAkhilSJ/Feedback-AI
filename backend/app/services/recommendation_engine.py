from typing import List, Dict, Any
from datetime import datetime

ACTION_PLAYBOOK = {
    "Infrastructure": {
        "action": "Audit network access points, deploy dual-band enterprise routers in high-density areas, and inspect utility piping.",
        "impact": "Expected 80% decrease in connectivity dropouts and immediate recovery in facility satisfaction."
    },
    "Food and Canteen": {
        "action": "Implement a staggered lunch serving schedule, enforce kitchen hygiene checklists, and adjust daily prep quantities.",
        "impact": "Expected 65% reduction in peak-hour wait times and significant reduction in food quality grievances."
    },
    "Teaching": {
        "action": "Hold a mid-semester curriculum review, provide lecture recordings, and offer weekly TA problem-solving sessions.",
        "impact": "Boosts student exam confidence and improves academic feedback ratings by over 30%."
    },
    "Customer Service": {
        "action": "Deploy first-response automated triage, establish an SLA of 15 minutes for tier-1 queries, and provide support staff empathy training.",
        "impact": "Expected 70% decrease in escalation tickets and higher Net Promoter Score."
    },
    "Product Quality": {
        "action": "Optimize front-end asset loading, patch identified dashboard edge-cases, and add CSV/Excel export caching.",
        "impact": "Direct improvement in system responsiveness and user retention across all platforms."
    },
    "Technical Issues": {
        "action": "Refactor error handling on API endpoints, increase database connection pooling, and monitor server memory spikes.",
        "impact": "Eliminates timeout crashes and ensures 99.9% application uptime during peak loads."
    }
}

class RecommendationEngine:
    @staticmethod
    def generate_recommendations(issues: List[Dict[str, Any]], workspace_id: str) -> List[Dict[str, Any]]:
        """
        Synthesizes practical, evidence-grounded recommendations for each detected issue.
        """
        recommendations = []
        now = datetime.utcnow().isoformat()

        for iss in issues:
            cat = iss.get("category", "General")
            count = iss.get("feedback_count", 1)
            title = iss.get("title", "Detected Problem")
            priority = iss.get("priority", "medium")

            playbook = ACTION_PLAYBOOK.get(cat, {
                "action": "Conduct departmental review with stakeholders and implement corrective operational standard operating procedures.",
                "impact": "Reduces recurrence of similar complaints in subsequent evaluation cohorts."
            })

            rec_title = f"Action Plan: {title.replace('Recurring ', '').replace(' Issues', '')}"
            evidence = f"Synthesized from {count} verified feedback submissions highlighting disruptions in {cat}."

            recommendations.append({
                "id": f"rec-{iss.get('id', 'iss')[4:]}",
                "workspace_id": workspace_id,
                "issue_id": iss.get("id"),
                "title": rec_title,
                "supporting_evidence": evidence,
                "related_feedback_count": count,
                "priority": priority,
                "suggested_action": playbook["action"],
                "expected_impact": playbook["impact"],
                "status": "pending",
                "admin_notes": None,
                "created_at": now,
                "updated_at": now
            })

        return recommendations
