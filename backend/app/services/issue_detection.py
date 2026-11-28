import hashlib
from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime
from app.services.priority_engine import PriorityEngine

class IssueDetector:
    @staticmethod
    def cluster_issues(records: List[Dict[str, Any]], workspace_id: str) -> List[Dict[str, Any]]:
        """
        Groups semantically related negative and problem records into cohesive detected issues.
        """
        # Filter for complaints / negative items
        negative_records = [
            r for r in records 
            if r.get("sentiment") == "negative" or r.get("priority") in {"critical", "high", "medium"}
        ]

        if not negative_records:
            return []

        # Cluster by category and primary topic
        clusters = defaultdict(list)
        for r in negative_records:
            cat = r.get("category", "General")
            topics = r.get("extracted_topics", [])
            primary_topic = topics[0] if topics else "General Issue"
            key = f"{cat}::{primary_topic}"
            clusters[key].append(r)

        detected_issues = []
        now = datetime.utcnow().isoformat()

        for key, group in clusters.items():
            cat, primary_topic = key.split("::", 1)
            count = len(group)
            sample_text = group[0].get("original_text", "")
            
            # Generate descriptive title
            title = f"Recurring {primary_topic} Issue in {cat}"
            if "wi-fi" in primary_topic.lower():
                title = "Erratic Campus Wi-Fi & Disconnection Issues"
            elif "water" in primary_topic.lower():
                title = "Hostel Water Supply & Heating Disruption"
            elif "food" in primary_topic.lower():
                title = "Canteen Food Quality & Service Delays"
            elif "teaching" in primary_topic.lower():
                title = "Lecture Scheduling & Syllabus Pace Concerns"
            elif "support" in primary_topic.lower():
                title = "Support Desk Response Delay & Ticket Escalation"

            # Determine aggregate severity & priority
            avg_score = sum(r.get("priority_score", 4.0) for r in group) / count
            # Elevate priority if recurring
            if count >= 10 and avg_score < 7.5:
                avg_score += 1.5

            priority, _, _ = PriorityEngine.calculate_priority(
                sample_text, "negative", -0.7, frequency_count=count
            )

            detected_issues.append({
                # Scope the cluster id to the workspace: the same complaint title
                # exists independently in each tenant, so a title-only hash would
                # collide on primary key and be skipped by the upsert. md5 keeps
                # the id stable across process restarts (hash() is salted).
                "id": f"iss-{hashlib.md5(f'{workspace_id}:{title}'.encode('utf-8')).hexdigest()[:8]}",
                "workspace_id": workspace_id,
                "title": title,
                "category": cat,
                "priority": priority,
                "severity": round(avg_score, 1),
                "status": "pending",
                "feedback_count": count,
                "first_detected_at": group[0].get("submission_date", now),
                "latest_reported_at": group[-1].get("submission_date", now),
                "trend_direction": "increasing" if count > 5 else "stable",
                "supporting_feedback_ids": [r.get("id") for r in group[:10]],
                "created_at": now
            })

        # Sort by severity descending
        detected_issues.sort(key=lambda x: x["severity"], reverse=True)
        return detected_issues
