import re
from typing import Dict, Any, Tuple

CRITICAL_TRIGGERS = [
    r"\b(danger|unsafe|hazard|injury|fire|emergency|electric shock)\b",
    r"\b(completely down|total outage|system crash|cannot work|unusable)\b",
    r"\b(illegal|harassment|fraud|stolen|breach|security leak)\b",
]

HIGH_SEVERITY_TRIGGERS = [
    r"\b(frequent|repeatedly|every day|worst|terrible|unacceptable|broken)\b",
    r"\b(disconnect|packet loss|freezing|not working|fail)\b",
]

class PriorityEngine:
    @staticmethod
    def calculate_priority(
        text: str,
        sentiment: str,
        sentiment_score: float,
        frequency_count: int = 1
    ) -> Tuple[str, float, str]:
        """
        Calculates a transparent priority score (0.0 to 10.0), priority category,
        and human-readable justification.
        """
        lower_text = text.lower()
        score = 0.0
        reasons = []

        # 1. Sentiment Factor (Up to 3.5 pts)
        if sentiment == "negative":
            # sentiment_score is between -1.0 and -0.05
            neg_intensity = abs(sentiment_score) # 0.05 to 1.0
            sentiment_pts = round(neg_intensity * 3.5, 2)
            score += sentiment_pts
            reasons.append(f"negative sentiment intensity ({sentiment_score:.2f})")
        elif sentiment == "neutral":
            score += 1.0
        else: # positive
            score += 0.0

        # 2. Severity Keywords Trigger (Up to 4.0 pts)
        has_critical = any(re.search(pat, lower_text) for pat in CRITICAL_TRIGGERS)
        has_high = any(re.search(pat, lower_text) for pat in HIGH_SEVERITY_TRIGGERS)

        if has_critical:
            score += 4.0
            reasons.append("critical safety/total system outage keywords detected")
        elif has_high:
            score += 2.5
            reasons.append("high-impact disruption keywords detected")

        # 3. Frequency / Concentration Factor (Up to 2.5 pts)
        if frequency_count > 20:
            score += 2.5
            reasons.append(f"high frequency ({frequency_count} repeated reports)")
        elif frequency_count > 5:
            score += 1.5
            reasons.append(f"recurring complaint cluster ({frequency_count} reports)")
        else:
            score += 0.5

        # Final score bounding
        final_score = min(round(score, 2), 10.0)

        # Categorization based on transparent boundaries
        if final_score >= 7.5:
            priority_level = "critical"
        elif final_score >= 5.0:
            priority_level = "high"
        elif final_score >= 3.0:
            priority_level = "medium"
        else:
            priority_level = "low"

        reasoning = f"Assigned {priority_level.upper()} priority (score: {final_score}/10) driven by: {', '.join(reasons)}."

        return priority_level, final_score, reasoning
