import re
from typing import List
from sklearn.feature_extraction.text import TfidfVectorizer

CANONICAL_TOPIC_PATTERNS = [
    (r"\b(wi-?fi|internet|network|bandwidth|disconnecting|offline)\b", "Wi-Fi & Connectivity"),
    (r"\b(hot water|cold water|shower|geyser|plumbing|tap)\b", "Water & Sanitation"),
    (r"\b(professor|teacher|lecture|explanation|teaching|faculty)\b", "Teaching Quality"),
    (r"\b(canteen|food|mess|lunch|taste|hygiene|snack)\b", "Food Quality & Canteen"),
    (r"\b(support|helpdesk|ticket|response time|staff)\b", "Support Response"),
    (r"\b(bug|crash|error|freeze|slow load|timeout)\b", "Software Stability"),
    (r"\b(bus|transport|shuttle|commute|transit)\b", "Campus Transportation"),
    (r"\b(refund|fee|expensive|billing|payment|invoice)\b", "Billing & Fees"),
    (r"\b(air condition|ac|fan|ventilation|heat)\b", "HVAC & Temperature"),
]

class TopicExtractor:
    @staticmethod
    def extract_topics(text: str, max_topics: int = 3) -> List[str]:
        """
        Extracts key topics and phrases from feedback text using pattern matching and TF-IDF key terms.
        """
        if not text:
            return ["General Feedback"]

        detected_topics = []
        lower_text = text.lower()

        # Check canonical high-level topics
        for pattern, topic_label in CANONICAL_TOPIC_PATTERNS:
            if re.search(pattern, lower_text):
                detected_topics.append(topic_label)

        # Fallback to keyphrase extraction via TF-IDF if few topics detected
        if len(detected_topics) < max_topics:
            try:
                # Simple n-gram frequency extraction on the single text
                words = [w for w in re.findall(r'\b[a-zA-Z]{3,}\b', lower_text) 
                         if w not in {'the', 'and', 'was', 'for', 'that', 'with', 'have', 'this', 'from', 'they'}]
                if words:
                    # Capture unique representative words
                    for w in words[:max_topics]:
                        capitalized = w.title()
                        if capitalized not in detected_topics:
                            detected_topics.append(capitalized)
            except Exception:
                pass

        if not detected_topics:
            detected_topics = ["General Feedback"]

        return detected_topics[:max_topics]
