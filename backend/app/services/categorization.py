import re
from typing import Optional, List

DOMAIN_TAXONOMY = {
    "Infrastructure": [
        "wifi", "wi-fi", "internet", "network", "bandwidth", "connection", "router", "signal",
        "building", "classroom", "hostel", "hall", "water", "electricity", "power", "ac",
        "air conditioning", "washroom", "toilet", "lab", "desk", "chair", "light", "facility"
    ],
    "Teaching": [
        "teacher", "professor", "faculty", "lecturer", "lecture", "class", "syllabus", "exam",
        "assignment", "grading", "teaching", "course", "curriculum", "concept", "explanation", "mentor"
    ],
    "Customer Service": [
        "support", "agent", "service", "helpdesk", "staff", "representative", "polite", "rude",
        "response time", "ticket", "assistance", "communication", "call", "chat", "email response"
    ],
    "Product Quality": [
        "product", "quality", "feature", "ui", "ux", "design", "durability", "material", "finish",
        "performance", "defect", "flaw", "reliability", "speed", "interface", "export", "dashboard"
    ],
    "Food and Canteen": [
        "food", "canteen", "cafeteria", "mess", "lunch", "dinner", "breakfast", "meal", "snack",
        "hygiene", "taste", "menu", "nutrition", "cleanliness", "cutlery", "water cooler"
    ],
    "Transportation": [
        "bus", "transport", "shuttle", "commute", "cab", "parking", "driver", "route", "timing", "transit"
    ],
    "Pricing": [
        "price", "cost", "fee", "expensive", "cheap", "charge", "refund", "subscription", "plan",
        "billing", "invoice", "payment", "value for money"
    ],
    "Technical Issues": [
        "bug", "crash", "error", "glitch", "loading", "server", "timeout", "down", "freeze", "fail",
        "login issue", "password reset", "api", "integration"
    ],
    "Events": [
        "event", "conference", "workshop", "fest", "webinar", "seminar", "stage", "sound", "organizer",
        "schedule", "seating", "registration"
    ],
    "Management": [
        "management", "admin", "administration", "policy", "rule", "decision", "leadership", "dean", "director"
    ]
}

class CategoryClassifier:
    @staticmethod
    def classify(text: str, override_category: Optional[str] = None) -> str:
        """
        Classifies feedback into one of the designated domain categories.
        If override_category is valid and specified, honors it.
        """
        if override_category and override_category in DOMAIN_TAXONOMY:
            return override_category

        if not text:
            return "Other"

        lower_text = text.lower()
        scores = {}

        for category, keywords in DOMAIN_TAXONOMY.items():
            count = 0
            for kw in keywords:
                # Word boundary match to avoid false partials
                if re.search(r'\b' + re.escape(kw) + r'\b', lower_text):
                    count += 1
            if count > 0:
                scores[category] = count

        if not scores:
            return "Other"

        # Return category with highest keyword matches
        return max(scores, key=scores.get)
