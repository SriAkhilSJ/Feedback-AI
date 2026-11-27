import re
import unicodedata
from typing import Dict, Any, List, Tuple

class TextPreprocessor:
    """
    Cleans, normalizes, and validates feedback text while preserving the original content.
    """

    @staticmethod
    def clean_text(raw_text: str) -> str:
        if not raw_text or not isinstance(raw_text, str):
            return ""

        # Normalize unicode characters
        text = unicodedata.normalize("NFKD", raw_text)
        
        # Replace multiple spaces, newlines, and tabs with single space
        text = re.sub(r"\s+", " ", text)
        
        # Strip leading and trailing whitespace
        text = text.strip()
        
        return text

    @staticmethod
    def is_valid_feedback(text: str, min_length: int = 3) -> bool:
        """
        Validates if text is meaningful feedback (not empty, not just punctuation).
        """
        cleaned = TextPreprocessor.clean_text(text)
        if len(cleaned) < min_length:
            return False
        # Must contain at least one alphanumeric character
        if not re.search(r"[a-zA-Z0-9]", cleaned):
            return False
        return True

    @staticmethod
    def detect_duplicates(records: List[Dict[str, Any]], text_key: str = "text") -> Tuple[List[Dict[str, Any]], int]:
        """
        Identifies and removes duplicate feedback within a batch, returning unique records and duplicate count.
        """
        seen_texts = set()
        unique_records = []
        duplicate_count = 0

        for r in records:
            raw_text = r.get(text_key, "")
            norm_key = TextPreprocessor.clean_text(str(raw_text)).lower()
            if not norm_key:
                continue
            if norm_key in seen_texts:
                duplicate_count += 1
            else:
                seen_texts.add(norm_key)
                unique_records.append(r)

        return unique_records, duplicate_count
