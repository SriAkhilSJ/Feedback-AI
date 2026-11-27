import logging
from typing import Dict, Any, Optional
import nltk

logger = logging.getLogger(__name__)

# Ensure VADER lexicon is downloaded
try:
    nltk.download('vader_lexicon', quiet=True)
    from nltk.sentiment.vader import SentimentIntensityAnalyzer
    vader_analyzer = SentimentIntensityAnalyzer()
except Exception as e:
    logger.warning(f"Could not load NLTK VADER analyzer: {e}. Fallback lexicons will be used.")
    vader_analyzer = None

class SentimentAnalyzer:
    @staticmethod
    def analyze(text: str, rating: Optional[int] = None) -> Dict[str, Any]:
        """
        Analyzes sentiment polarity, score, and confidence.
        Optionally uses numerical rating (1-5) as a calibrating signal.
        """
        if not text:
            return {"sentiment": "neutral", "score": 0.0, "confidence": 0.5}

        compound = 0.0
        confidence = 0.5

        if vader_analyzer:
            scores = vader_analyzer.polarity_scores(text)
            compound = round(scores['compound'], 4)
            # Confidence based on polarization strength
            pos = scores['pos']
            neg = scores['neg']
            neu = scores['neu']
            confidence = round(max(pos, neg, neu), 2)
        else:
            # Fallback keyword-based heuristic
            lower_text = text.lower()
            positive_words = ["great", "excellent", "good", "fast", "helpful", "amazing", "love", "satisfied", "best"]
            negative_words = ["slow", "bad", "terrible", "worst", "broken", "issue", "poor", "complaint", "fail", "delay"]
            pos_count = sum(1 for w in positive_words if w in lower_text)
            neg_count = sum(1 for w in negative_words if w in lower_text)
            if pos_count > neg_count:
                compound = 0.6
                confidence = 0.75
            elif neg_count > pos_count:
                compound = -0.6
                confidence = 0.75
            else:
                compound = 0.0
                confidence = 0.5

        # Incorporate rating if present to refine accuracy
        if rating is not None:
            if rating <= 2 and compound > -0.05:
                compound = max(compound - 0.4, -0.8)
            elif rating >= 4 and compound < 0.05:
                compound = min(compound + 0.4, 0.8)

        # Classify based on compound threshold
        if compound >= 0.05:
            sentiment_type = "positive"
        elif compound <= -0.05:
            sentiment_type = "negative"
        else:
            sentiment_type = "neutral"

        return {
            "sentiment": sentiment_type,
            "score": compound,
            "confidence": confidence
        }
