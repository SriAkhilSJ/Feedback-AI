from typing import List, Dict, Any, Optional
from collections import Counter

class HistoricalAnalyzer:
    @staticmethod
    def compare_cohorts(
        records_a: List[Dict[str, Any]],
        records_b: List[Dict[str, Any]],
        name_a: str = "Cohort A",
        name_b: str = "Cohort B"
    ) -> Dict[str, Any]:
        """
        Calculates mathematical delta comparisons between two datasets:
        sentiment shift, category distribution differences, and complaint trajectories.
        """
        total_a = len(records_a) or 1
        total_b = len(records_b) or 1

        # Sentiment breakdown A
        pos_a = sum(1 for r in records_a if r.get("sentiment") == "positive")
        neg_a = sum(1 for r in records_a if r.get("sentiment") == "negative")
        neu_a = total_a - (pos_a + neg_a)

        # Sentiment breakdown B
        pos_b = sum(1 for r in records_b if r.get("sentiment") == "positive")
        neg_b = sum(1 for r in records_b if r.get("sentiment") == "negative")
        neu_b = total_b - (pos_b + neg_b)

        pos_rate_a = round((pos_a / total_a) * 100, 1)
        neg_rate_a = round((neg_a / total_a) * 100, 1)
        pos_rate_b = round((pos_b / total_b) * 100, 1)
        neg_rate_b = round((neg_b / total_b) * 100, 1)

        sentiment_shift = round(pos_rate_b - pos_rate_a, 1)
        complaint_drop_pct = round(((neg_a - neg_b) / (neg_a or 1)) * 100, 1)

        # Category comparison
        cats_a = Counter(r.get("category", "Other") for r in records_a)
        cats_b = Counter(r.get("category", "Other") for r in records_b)
        all_categories = list(set(list(cats_a.keys()) + list(cats_b.keys())))

        category_comparison = []
        for cat in all_categories:
            cnt_a = cats_a.get(cat, 0)
            cnt_b = cats_b.get(cat, 0)
            category_comparison.append({
                "category": cat,
                "count_a": cnt_a,
                "percentage_a": round((cnt_a / total_a) * 100, 1),
                "count_b": cnt_b,
                "percentage_b": round((cnt_b / total_b) * 100, 1),
                "diff": cnt_b - cnt_a
            })

        # Trajectory verdict
        if sentiment_shift > 5.0 and complaint_drop_pct > 10.0:
            verdict = "Significant Positive Trajectory: Recurring complaints dropped and positive sentiment rose substantially."
            direction = "improving"
        elif sentiment_shift < -5.0:
            verdict = "Declining Satisfaction: Negative complaints expanded in volume."
            direction = "declining"
        else:
            verdict = "Stable Performance: Metric levels remained consistent between cohorts."
            direction = "stable"

        return {
            "cohort_a": {
                "name": name_a,
                "total_feedback": total_a,
                "positive_count": pos_a,
                "positive_rate": pos_rate_a,
                "negative_count": neg_a,
                "negative_rate": neg_rate_a,
                "neutral_count": neu_a
            },
            "cohort_b": {
                "name": name_b,
                "total_feedback": total_b,
                "positive_count": pos_b,
                "positive_rate": pos_rate_b,
                "negative_count": neg_b,
                "negative_rate": neg_rate_b,
                "neutral_count": neu_b
            },
            "deltas": {
                "sentiment_shift_percentage": sentiment_shift,
                "complaint_reduction_percentage": complaint_drop_pct,
                "trajectory_direction": direction,
                "executive_verdict": verdict,
                "category_breakdown": category_comparison
            }
        }
